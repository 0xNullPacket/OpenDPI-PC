import datetime
import sys
import customtkinter as ctk
from engine import DpiProxyEngine

ctk.set_appearance_mode("dark")


def set_windows_proxy(enable: bool, server: str = "127.0.0.1:10808") -> bool:
    if sys.platform != "win32":
        return False
    try:
        import winreg
        import ctypes

        path = r"Software\Microsoft\Windows\CurrentVersion\Internet Settings"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path, 0, winreg.KEY_WRITE) as key:
            winreg.SetValueEx(key, "ProxyEnable", 0, winreg.REG_DWORD, 1 if enable else 0)
            if enable:
                winreg.SetValueEx(key, "ProxyServer", 0, winreg.REG_SZ, server)
        ctypes.windll.Wininet.InternetSetOptionW(0, 39, 0, 0)
        ctypes.windll.Wininet.InternetSetOptionW(0, 37, 0, 0)
        return True
    except Exception:
        return False


class OpenDPIDesktop(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("OpenDPI-PC — 0xNullPacket")
        self.geometry("460x620")
        self.resizable(False, False)
        self.configure(fg_color="#09090B")

        self.lang = "tr"
        self.engine = DpiProxyEngine(
            host="127.0.0.1",
            port=10808,
            chunk_size=3,
            log_callback=self.safe_log,
        )

        self._build_ui()
        self.apply_language()
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def is_tr(self):
        return self.lang == "tr"

    def _build_ui(self):
        top_frame = ctk.CTkFrame(self, fg_color="transparent")
        top_frame.pack(fill="x", padx=20, pady=(20, 14))

        title_box = ctk.CTkFrame(top_frame, fg_color="transparent")
        title_box.pack(side="left")

        ctk.CTkLabel(
            title_box, text="OpenDPI-PC", font=("Consolas", 26, "bold"), text_color="#FFFFFF"
        ).pack(anchor="w")

        ctk.CTkLabel(
            title_box, text="by 0xNullPacket • Desktop Engine", font=("Segoe UI", 11), text_color="#FF6F00"
        ).pack(anchor="w")

        self.btn_lang = ctk.CTkButton(
            top_frame,
            text="EN",
            width=46,
            height=32,
            corner_radius=10,
            fg_color="#121216",
            hover_color="#23232A",
            border_width=1,
            border_color="#23232A",
            text_color="#FF6F00",
            font=("Consolas", 12, "bold"),
            command=self.toggle_lang,
        )
        self.btn_lang.pack(side="right", padx=(8, 0))

        self.lbl_badge = ctk.CTkLabel(
            top_frame,
            text="● PASİF",
            fg_color="#121216",
            corner_radius=10,
            width=88,
            height=32,
            text_color="#A1A1AA",
            font=("Consolas", 11, "bold"),
        )
        self.lbl_badge.pack(side="right")

        center_card = ctk.CTkFrame(
            self, fg_color="#121216", corner_radius=16, border_width=1, border_color="#23232A"
        )
        center_card.pack(fill="x", padx=20, pady=(0, 14))

        self.btn_toggle = ctk.CTkButton(
            center_card,
            text="BAŞLAT",
            width=160,
            height=160,
            corner_radius=80,
            fg_color="#16161C",
            hover_color="#22222B",
            border_width=3,
            border_color="#FF6F00",
            text_color="#FF6F00",
            font=("Consolas", 18, "bold"),
            command=self.toggle_engine,
        )
        self.btn_toggle.pack(pady=(32, 16))

        self.lbl_status = ctk.CTkLabel(
            center_card,
            text="Bağlantı hazır. Başlatmak için dokunun.",
            text_color="#D4D4D8",
            font=("Segoe UI", 12),
        )
        self.lbl_status.pack(pady=(0, 26))

        info_row = ctk.CTkFrame(self, fg_color="transparent")
        info_row.pack(fill="x", padx=20, pady=(0, 14))
        info_row.grid_columnconfigure((0, 1), weight=1)

        proxy_card = ctk.CTkFrame(
            info_row, fg_color="#121216", corner_radius=14, border_width=1, border_color="#23232A"
        )
        proxy_card.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.lbl_proxy_title = ctk.CTkLabel(
            proxy_card, text="YEREL PROXY", text_color="#71717A", font=("Segoe UI", 10, "bold")
        )
        self.lbl_proxy_title.pack(anchor="w", padx=14, pady=(12, 0))
        ctk.CTkLabel(
            proxy_card, text="127.0.0.1:10808", text_color="#FFFFFF", font=("Consolas", 13, "bold")
        ).pack(anchor="w", padx=14, pady=(2, 12))

        engine_card = ctk.CTkFrame(
            info_row, fg_color="#121216", corner_radius=14, border_width=1, border_color="#23232A"
        )
        engine_card.grid(row=0, column=1, sticky="ew", padx=(6, 0))
        self.lbl_engine_title = ctk.CTkLabel(
            engine_card, text="BYPASS MOTORU", text_color="#71717A", font=("Segoe UI", 10, "bold")
        )
        self.lbl_engine_title.pack(anchor="w", padx=14, pady=(12, 0))
        ctk.CTkLabel(
            engine_card, text="TLS SNI Fast", text_color="#FF6F00", font=("Consolas", 13, "bold")
        ).pack(anchor="w", padx=14, pady=(2, 12))

        log_card = ctk.CTkFrame(
            self, fg_color="#121216", corner_radius=14, border_width=1, border_color="#23232A"
        )
        log_card.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        self.lbl_log_title = ctk.CTkLabel(
            log_card, text="> SİSTEM GÜNLÜĞÜ", text_color="#FF6F00", font=("Consolas", 11, "bold")
        )
        self.lbl_log_title.pack(anchor="w", padx=14, pady=(12, 4))

        self.txt_log = ctk.CTkTextbox(
            log_card,
            fg_color="#0D0D0F",
            text_color="#A1A1AA",
            font=("Consolas", 11),
            corner_radius=8,
            border_width=0,
        )
        self.txt_log.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self.safe_log("[INIT] OpenDPI-PC v1.1 ready (Auto-Proxy + Fast Mode)")

    def toggle_lang(self):
        self.lang = "en" if self.is_tr() else "tr"
        self.apply_language()
        self.safe_log(
            "[LANG] Dil Türkçe olarak ayarlandı" if self.is_tr() else "[LANG] Language switched to English"
        )

    def apply_language(self):
        if self.is_tr():
            self.btn_lang.configure(text="EN")
            self.lbl_proxy_title.configure(text="YEREL PROXY")
            self.lbl_engine_title.configure(text="BYPASS MOTORU")
            self.lbl_log_title.configure(text="> SİSTEM GÜNLÜĞÜ")
        else:
            self.btn_lang.configure(text="TR")
            self.lbl_proxy_title.configure(text="LOCAL PROXY")
            self.lbl_engine_title.configure(text="BYPASS ENGINE")
            self.lbl_log_title.configure(text="> SYSTEM LOG")
        self.update_state(self.engine.is_running)

    def toggle_engine(self):
        if not self.engine.is_running:
            self.engine.start()
            ok = set_windows_proxy(True, "127.0.0.1:10808")
            self.update_state(True)
            if ok:
                self.safe_log("[PROXY] Windows sistem proxy açıldı" if self.is_tr() else "[PROXY] Windows system proxy enabled")
            self.safe_log(
                "[ENGINE] Hızlı TLS SNI parçalama aktif" if self.is_tr() else "[ENGINE] Fast TLS SNI fragmentation active"
            )
        else:
            set_windows_proxy(False)
            self.engine.stop()
            self.update_state(False)
            self.safe_log("[PROXY] Windows sistem proxy kapatıldı" if self.is_tr() else "[PROXY] Windows system proxy disabled")

    def update_state(self, active: bool):
        if active:
            self.btn_toggle.configure(
                text="DURDUR" if self.is_tr() else "STOP",
                fg_color="#FF6F00",
                hover_color="#E65100",
                border_color="#FFB74D",
                text_color="#09090B",
            )
            self.lbl_badge.configure(
                text="● AKTİF" if self.is_tr() else "● ACTIVE", text_color="#00E676"
            )
            self.lbl_status.configure(
                text="DPI Bypass çalışıyor • Sistem proxy aktif"
                if self.is_tr()
                else "DPI Bypass running • System proxy active"
            )
        else:
            self.btn_toggle.configure(
                text="BAŞLAT" if self.is_tr() else "START",
                fg_color="#16161C",
                hover_color="#22222B",
                border_color="#FF6F00",
                text_color="#FF6F00",
            )
            self.lbl_badge.configure(
                text="● PASİF" if self.is_tr() else "● IDLE", text_color="#A1A1AA"
            )
            self.lbl_status.configure(
                text="Bağlantı hazır. Başlatmak için dokunun."
                if self.is_tr()
                else "Ready to connect. Tap to start."
            )

    def safe_log(self, msg: str):
        now = datetime.datetime.now().strftime("%H:%M:%S")
        self.after(0, self._append_log, f"[{now}] {msg}\n")

    def _append_log(self, text: str):
        self.txt_log.insert("end", text)
        self.txt_log.see("end")

    def on_close(self):
        set_windows_proxy(False)
        if self.engine.is_running:
            self.engine.stop()
        self.destroy()


if __name__ == "__main__":
    app = OpenDPIDesktop()
    app.mainloop()
