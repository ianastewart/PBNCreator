import requests

import tkinter as tk
import tkinter.ttk as ttk
from tkinter import filedialog
from threading import Thread


class Gui(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Upload pbn to Brian")
        self.geometry("600x400")
        self.lbl_filename = tk.Label(self, text="Filename", fg="blue", bg="white")
        self.lbl_filename.pack(pady=10)
        self.btn_browse = tk.Button(
            self, text="Browse for a pbn file", command=self.select_file
        )
        self.btn_browse.pack(pady=10)
        self.btn_upload = tk.Button(
            self, text="Upload", command=self.start_upload_thread
        )
        self.btn_upload.config(state=tk.DISABLED)
        self.btn_upload.pack(pady=10)
        self.filename = None

    def select_file(self):
        self.filename = filedialog.askopenfilename(
            title="Select a file",
            filetypes=((".pbn files", "*.pbn"), ("All files", "*.*")),
        )
        if self.filename:
            self.lbl_filename.config(text=self.filename)
            self.btn_upload.config(state=tk.NORMAL)

    def start_upload_thread(self):
        thread = Thread(target=self.upload_wrapper)
        thread.start()

    def upload_wrapper(self):
        self.btn_upload.config(state=tk.DISABLED)
        self.btn_browse.config(state=tk.DISABLED)
        response = upload_pbn(self.filename)
        if response.status_code != 200:
            self.lbl_filename.config(text="Upload failed")
            return
        self.lbl_filename.config(text=f"{self.filename} has been uploaded")
        self.btn_browse.config(state=tk.NORMAL)


def upload_pbn(filename):
    with open(filename, "rb") as f:
        url = "https://www.brianbridge.net/cgi-bin/brian2puthandrecordxml.cgi"
        params = {"SLOT": "RuffDiamonds", "PASSWORD": "cwltc"}
        data = {"name": "upload", "filename": "250805.pbn"}
        files = {"file": f}
        r = requests.post(url, files=files, data=data, params=params)
        return r


root = Gui()
root.mainloop()
