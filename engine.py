import asyncio
import json
import socket
import ssl
import threading
import time
import urllib.request


class DpiProxyEngine:
    def __init__(self, host="127.0.0.1", port=10808, chunk_size=3, log_callback=None):
        self.host = host
        self.port = port
        self.chunk_size = chunk_size
        self.log_callback = log_callback
        self._loop = None
        self._server = None
        self._thread = None
        self.is_running = False
        self._dns_cache = {}
        self._ssl_ctx = ssl.create_default_context()

    def log(self, message: str):
        if self.log_callback:
            self.log_callback(message)

    def start(self):
        if self.is_running:
            return
        self.is_running = True
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()

    def stop(self):
        if not self.is_running:
            return
        self.is_running = False
        if self._loop and self._server:
            self._loop.call_soon_threadsafe(self._server.close)
        if self._loop:
            self._loop.call_soon_threadsafe(self._loop.stop)
        self.log("[STOP] Proxy engine stopped")

    def _run_loop(self):
        self._loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._loop)
        try:
            self._server = self._loop.run_until_complete(
                asyncio.start_server(self._handle_client, self.host, self.port, backlog=128)
            )
            self.log(f"[OK] Listening on {self.host}:{self.port} (Built-in DoH + Fast Mode)")
            self._loop.run_forever()
        except Exception as e:
            self.log(f"[ERR] {e}")
        finally:
            self.is_running = False
            self._loop.close()

    def _resolve_doh_sync(self, domain: str) -> str:
        # IP adresi zaten geldiyse direkt dön
        try:
            socket.inet_aton(domain)
            return domain
        except OSError:
            pass

        # Cache kontrolü (5 dakika geçerli)
        cached = self._dns_cache.get(domain)
        if cached and (time.time() - cached[1]) < 300:
            return cached[0]

        # Önce doğrudan IP üzerinden şifreli DNS (DoH) dene (İSS DNS engelini atlar)
        urls = [
            f"https://1.1.1.1/dns-query?name={domain}&type=A",
            f"https://8.8.8.8/resolve?name={domain}&type=A",
        ]
        for url in urls:
            try:
                req = urllib.request.Request(
                    url,
                    headers={"Accept": "application/dns-json", "User-Agent": "OpenDPI-PC/1.2"},
                )
                with urllib.request.urlopen(req, context=self._ssl_ctx, timeout=4) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                    for ans in data.get("Answer", []):
                        if ans.get("type") == 1:
                            ip = ans.get("data")
                            self._dns_cache[domain] = (ip, time.time())
                            return ip
            except Exception:
                continue

        # Hiçbiri olmazsa sistem DNS'ine düş
        return domain

    def _set_nodelay(self, writer: asyncio.StreamWriter):
        sock = writer.get_extra_info("socket")
        if sock is not None:
            try:
                sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            except Exception:
                pass

    async def _pipe(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter, fragment_first=False):
        first_packet = True
        try:
            while not reader.at_eof():
                data = await reader.read(65536)
                if not data:
                    break
                if fragment_first and first_packet and len(data) > 5 and data[0] == 0x16 and data[1] == 0x03:
                    first_packet = False
                    part1 = data[: self.chunk_size]
                    part2 = data[self.chunk_size :]
                    writer.write(part1)
                    await writer.drain()
                    await asyncio.sleep(0.002)
                    writer.write(part2)
                    await writer.drain()
                else:
                    first_packet = False
                    writer.write(data)
                    await writer.drain()
        except Exception:
            pass
        finally:
            try:
                writer.close()
                await writer.wait_closed()
            except Exception:
                pass

    async def _handle_client(self, client_reader: asyncio.StreamReader, client_writer: asyncio.StreamWriter):
        self._set_nodelay(client_writer)
        try:
            header = await asyncio.wait_for(client_reader.readuntil(b"\r\n\r\n"), timeout=10.0)
            first_line = header.split(b"\r\n", 1)[0].decode(errors="ignore")
            parts = first_line.split()
            if len(parts) < 2:
                client_writer.close()
                return

            method, target = parts[0], parts[1]

            if method == "CONNECT":
                host, port_str = target.rsplit(":", 1)
                port = int(port_str)

                # Alan adını kendi yerleşik şifreli DNS motorumuzla çöz
                resolved_ip = await self._loop.run_in_executor(None, self._resolve_doh_sync, host)

                remote_reader, remote_writer = await asyncio.wait_for(
                    asyncio.open_connection(resolved_ip, port), timeout=10.0
                )
                self._set_nodelay(remote_writer)
                client_writer.write(b"HTTP/1.1 200 Connection Established\r\n\r\n")
                await client_writer.drain()

                await asyncio.gather(
                    self._pipe(client_reader, remote_writer, fragment_first=True),
                    self._pipe(remote_reader, client_writer, fragment_first=False),
                )
            else:
                client_writer.write(b"HTTP/1.1 405 Method Not Allowed\r\n\r\n")
                await client_writer.drain()
                client_writer.close()
        except Exception:
            try:
                client_writer.close()
            except Exception:
                pass
