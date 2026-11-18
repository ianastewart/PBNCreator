"""
PBNAnalyse - browse for an existing pbn file, choose a range of boards and
produce a pdf showing the hands and double dummy (makeable contracts) analysis.

Run:  python PBNAnalyse.py   (from the project folder so that dds-64.dll is found)
"""
import os
import re
import sys
import tempfile
from tkinter import *
from tkinter import filedialog, messagebox

from fpdf import FPDF

BOARDS_PER_PAGE = 30
TAG_RE = re.compile(r'^\[(\w+)\s+"(.*)"\]\s*$')


def parse_pbn(path):
    """Return (header, boards). header has Event/Site/Date.
    boards is a list of dicts with keys board, deal, dd (dd may be '')."""
    header = {"Event": "", "Site": "", "Date": ""}
    boards = []
    current = None
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            m = TAG_RE.match(line.strip())
            if not m:
                continue
            tag, value = m.groups()
            if tag == "Board":
                current = {"board": int(value) if value.isdigit() else len(boards) + 1,
                           "deal": "", "dd": "", "vul": ""}
                boards.append(current)
            elif tag in header:
                if value and not header[tag]:
                    header[tag] = value
            elif current is not None:
                if tag == "Deal":
                    current["deal"] = value
                elif tag == "Vulnerable":
                    current["vul"] = value
                elif tag == "DoubleDummyTricks":
                    current["dd"] = value
    # keep only the first copy of each board number
    unique = []
    seen = set()
    for b in boards:
        if b["deal"] and b["board"] not in seen:
            seen.add(b["board"])
            unique.append(b)
    return header, unique


VUL_NAMES = {"none": "None", "love": "None", "-": "None", "ns": "NS", "ew": "EW",
             "all": "All", "both": "All"}
VUL_DDS = {"None": 0, "All": 1, "NS": 2, "EW": 3}
VUL_BY_BOARD = ["None", "NS", "EW", "All", "NS", "EW", "All", "None",
                "EW", "All", "None", "NS", "All", "None", "NS", "EW"]


def board_vulnerability(b):
    v = VUL_NAMES.get(b["vul"].strip().lower())
    return v or VUL_BY_BOARD[(b["board"] - 1) % 16]


def build_diagram_pdf(header, boards):
    """Like build_pdf but one compass diagram per board, 8 per page."""
    import PBNPrintHandRecords as pbnp
    import PBNdds
    import PBNMakefiles as makefiles

    pdf = FPDF()
    deals, dds, vuls, pars = [], [], [], []
    for b in boards:
        dd = b["dd"] if len(b["dd"]) == 20 else makefiles.get_dd_tricks(b["deal"])
        vul = board_vulnerability(b)
        try:
            par = PBNdds.get_par(b["deal"].encode("utf-8"), VUL_DDS[vul])
        except Exception:
            par = None
        deals.append(b["deal"]); dds.append(dd); vuls.append(vul); pars.append(par)
    pbnp.print_diagram_boards(
        _heading(header), deals, dds, [b["board"] for b in boards], vuls, pars, pdf
    )
    return pdf


def _heading(header):
    heading = {
        "Site": header["Site"],
        "Event": header["Event"],
        "PlayDate": header["Date"].replace("/", "."),
    }
    m = re.fullmatch(r"(\d\d)\.(\d\d)\.(\d\d)(\d\d)", heading["PlayDate"])
    if m:
        heading["PlayDate"] = "%s.%s.%s" % (m.group(1), m.group(2), m.group(4))
    return heading


def build_pdf(header, boards):
    """Return an FPDF with the given boards laid out, up to 30 per page."""
    import PBNPrintHandRecords as pbnp

    pdf = FPDF()
    heading = {
        "Site": header["Site"],
        "Event": header["Event"],
        "PlayDate": header["Date"].replace("/", "."),
    }
    # headings expect DD.MM.YY; convert DD.MM.YYYY if necessary
    m = re.fullmatch(r"(\d\d)\.(\d\d)\.(\d\d)(\d\d)", heading["PlayDate"])
    if m:
        heading["PlayDate"] = "%s.%s.%s" % (m.group(1), m.group(2), m.group(4))
    dd_data = []
    for b in boards:
        dd = b["dd"]
        if len(dd) != 20:
            import PBNMakefiles as makefiles

            dd = makefiles.get_dd_tricks(b["deal"])
        dd_data.append(dd)
    for i in range(0, len(boards), BOARDS_PER_PAGE):
        chunk = boards[i : i + BOARDS_PER_PAGE]
        pbnp.print_pbn_file(
            heading,
            [b["deal"] for b in chunk],
            dd_data[i : i + BOARDS_PER_PAGE],
            len(chunk),
            board_numbers=[b["board"] for b in chunk],
            out_pdf=pdf,
        )
    return pdf


class App:
    def __init__(self, root):
        self.root = root
        self.header = None
        self.boards = []
        root.title("PBN Analysis")
        root.geometry("460x235")
        root.resizable(False, False)

        Label(root, text="PBN file:").place(x=20, y=25)
        self.path_var = StringVar()
        Entry(root, textvariable=self.path_var, width=40, state="readonly").place(x=80, y=25)
        Button(root, text="Browse...", command=self.browse).place(x=380, y=21)

        self.info = Label(root, text="No file selected", anchor="w")
        self.info.place(x=20, y=65)

        Label(root, text="Start board:").place(x=20, y=105)
        self.start = Spinbox(root, from_=1, to=1, width=5)
        self.start.place(x=100, y=105)
        Label(root, text="End board:").place(x=190, y=105)
        self.end = Spinbox(root, from_=1, to=1, width=5)
        self.end.place(x=265, y=105)

        self.diagram = IntVar()
        Checkbutton(root, text="Compass diagram layout (8 per page)",
                    variable=self.diagram).place(x=20, y=135)

        self.button = Button(root, text="Create PDF", width=14,
                             command=self.create, state=DISABLED)
        self.button.place(x=20, y=165)
        self.status = Label(root, text="", anchor="w")
        self.status.place(x=20, y=200)

    def browse(self):
        path = filedialog.askopenfilename(
            title="Select a pbn file",
            filetypes=[("PBN files", "*.pbn"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            header, boards = parse_pbn(path)
        except OSError as e:
            messagebox.showerror("Error", "Cannot read file: %s" % e)
            return
        if not boards:
            messagebox.showerror("Error", "No boards found in that file.")
            return
        self.header, self.boards = header, boards
        self.path_var.set(path)
        numbers = [b["board"] for b in boards]
        lo, hi = min(numbers), max(numbers)
        self.info.config(text="%d boards in file (numbered %d to %d)" % (len(boards), lo, hi))
        for sp, val in ((self.start, lo), (self.end, hi)):
            sp.config(from_=lo, to=hi)
            sp.delete(0, END)
            sp.insert(0, str(val))
        self.button.config(state=NORMAL)
        self.status.config(text="")

    def create(self):
        try:
            first, last = int(self.start.get()), int(self.end.get())
        except ValueError:
            messagebox.showerror("Error", "Start and end must be board numbers.")
            return
        if first > last:
            messagebox.showerror("Error", "Start board is after end board.")
            return
        selected = [b for b in self.boards if first <= b["board"] <= last]
        if not selected:
            messagebox.showerror("Error", "No boards in that range.")
            return
        initial = os.path.splitext(os.path.basename(self.path_var.get()))[0]
        out = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            initialfile="%s_boards_%d-%d.pdf" % (initial, first, last),
            filetypes=[("PDF files", "*.pdf")],
        )
        if not out:
            return
        self.status.config(text="Analysing %d boards..." % len(selected))
        self.root.update_idletasks()
        try:
            pdf = (build_diagram_pdf if self.diagram.get() else build_pdf)(self.header, selected)
            pdf.output(out)
        except Exception as e:
            messagebox.showerror("Error", "Could not create PDF: %s" % e)
            self.status.config(text="")
            return
        self.status.config(text="Saved %s" % out)
        try:
            os.startfile(out)
        except (AttributeError, OSError):
            pass


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))  # PBNdds loads dds-64.dll from cwd
    root = Tk()
    App(root)
    root.mainloop()
