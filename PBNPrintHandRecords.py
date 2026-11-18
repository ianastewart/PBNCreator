# PBNprinthandlayouts

import datetime
import math
import os
import tempfile

from fpdf import FPDF

# layout limits
left_margin = 8
board_column_width = 9
dealer_column_width = 12
hands_width = 43
HCP_width = 7
dd_width = 28
layout_width = left_margin + 2 * (
    board_column_width + dealer_column_width + hands_width + HCP_width + dd_width
)
heading_height = 4
deal_height = 17
top_line = 20
line_separation = 4  # height of each line of hands, HCP
dd_line_separation = 3  # height of each line of double dummy
convert_table1 = {"a": "10", "b": "11", "c": "12", "d": "13"}
HCP_values = {"A": 4, "K": 3, "Q": 2, "J": 1}
points = ["N", "S", "E", "W"]
suit_chars = ["ª", "©", "¨", "§"]  # ♠♥♦♣ in Symbol font
dealer_vulnerable_list = [
    "N/None",
    "E/N-S",
    "S/E-W",
    "W/Both",
    "N/N-S",
    "E/E-W",
    "S/Both",
    "W/None",
    "N/E-W",
    "E/Both",
    "S/None",
    "W/N-S",
    "N/Both",
    "E/None",
    "S/N-S",
    "W/E-W",
]

# remove any existing pdf files in the temporary directory if possible
# Beware that some of the pdf files in the directory may be used by another process or be inaccessible so
# use a try/except block and ignore any pdf files that cannot be deleted
tempfile_directory = tempfile.gettempdir()
files_in_directory = os.listdir(tempfile_directory)
filtered_files = [file for file in files_in_directory if file.endswith(".pdf")]
for file in filtered_files:
    path_to_file = os.path.join(tempfile_directory, file)
    try:
        os.remove(path_to_file)
    except:
        continue

f = tempfile.mktemp(".pdf")
pdf = FPDF()


def print_pbn_file(
    return_heading_data,
    return_hand_data,
    return_dd_data,
    no_of_boards,
    seats="NSEW",
    board_numbers=None,
    out_pdf=None,
):
    """board_numbers: optional list of board numbers to show (default 1..no_of_boards).
    out_pdf: optional FPDF to draw on instead of the module level one."""
    global pdf
    if out_pdf is not None:
        pdf = out_pdf
    if board_numbers is None:
        board_numbers = list(range(1, no_of_boards + 1))

    Site = return_heading_data["Site"]
    Event = return_heading_data["Event"]
    PlayDate = return_heading_data["PlayDate"]

    pdf.add_page()
    PrintHeadings(Site, Event, PlayDate, pdf)
    full_detail = len(seats) == 4
    draw_lines(pdf, no_of_boards, full_detail)
    for board_num in range(no_of_boards):
        board_no = board_numbers[board_num]
        position = board_num + 1  # position on the sheet decides the column
        x_origin = left_margin
        if position % 2 == 0:  # is position even
            x_origin = (
                left_margin
                + board_column_width
                + dealer_column_width
                + hands_width
                + HCP_width
                + dd_width
            )
        y_origin = top_line + heading_height + math.floor(board_num / 2) * deal_height
        pdf.set_xy(x_origin, y_origin)
        # Board number
        pdf.set_font("Helvetica", size=16)
        pdf.cell(board_column_width, deal_height, txt=str(board_no), ln=0, align="C")
        # Dealer/Vul
        if full_detail:
            PrintDealerVul(board_no, pdf, x_origin, y_origin)
        # Hands
        deal = return_hand_data[board_num]
        sorted_hands = print_hands(deal, pdf, x_origin, y_origin, seats)
        # HCP
        if full_detail:
            PrintHCP(sorted_hands, pdf, x_origin, y_origin)
        # Double Dummy
        if full_detail:
            ddtricks = return_dd_data[board_num]
            PrintDoubleDummy(ddtricks, pdf, x_origin, y_origin)
    return pdf, f


def PrintDealerVul(board_no, pdf, x_origin, y_origin):
    pdf.set_font("Helvetica", size=8)
    text = dealer_vulnerable_list[int(math.fmod(board_no, 16) - 1)]
    pdf.set_xy(x_origin + board_column_width, y_origin)
    pdf.cell(dealer_column_width, deal_height, txt=text, ln=0, align="C")


# Calculate HCP list - This is a list containing HCP for suits in the order N,E,S,W
def Calculate_HCP(sorted_hands):
    HCP_list = []
    for hand in sorted_hands:
        HCP = 0
        if hand == "":
            continue
        for card in hand:
            if card.isalpha() and card != "T":
                HCP += HCP_values[card]
        HCP_list.append(str(HCP))
    return HCP_list


# layout HCP


def PrintHCP(sorted_hands, pdf, x_origin, y_origin):
    HCP_list = Calculate_HCP(sorted_hands)
    pdf.set_font("Helvetica", size=9)
    # text=''
    HCP_origin = x_origin + board_column_width + dealer_column_width + hands_width
    for i in range(4):
        pdf.set_xy(HCP_origin, y_origin + (i * line_separation))
        text = HCP_list[i]
        pdf.cell(HCP_width, line_separation, ln=1, txt=text, align="C")


def draw_lines(pdf, no_of_boards, full_detail=True):
    """This function draws the grid lines on the printed sheets."""
    no_of_rows = int(no_of_boards / 2)
    if no_of_boards % 2 != 0:
        no_of_rows += 1  # if odd number of boards draw and extra row
    # Horizontal lines
    pdf.line(left_margin, top_line, layout_width, top_line)
    pdf.line(
        left_margin, top_line + heading_height, layout_width, top_line + heading_height
    )
    for i in range(no_of_rows):
        i = i + 1
        row_y = top_line + heading_height + (deal_height * i)
        pdf.line(left_margin, row_y, layout_width, row_y)
    # Vertical lines
    pdf.line(left_margin, top_line, left_margin, row_y)
    x = left_margin + board_column_width
    pdf.line(x, top_line, x, row_y)
    x += dealer_column_width
    pdf.line(x, top_line, x, row_y)
    x += hands_width
    if full_detail:
        pdf.line(x, top_line, x, row_y)
    x += HCP_width
    if full_detail:
        pdf.line(x, top_line, x, row_y)
    x += dd_width
    pdf.line(x, top_line, x, row_y)
    x += board_column_width
    pdf.line(x, top_line, x, row_y)
    x += dealer_column_width
    pdf.line(x, top_line, x, row_y)
    x += hands_width
    if full_detail:
        pdf.line(x, top_line, x, row_y)
    x += HCP_width
    if full_detail:
        pdf.line(x, top_line, x, row_y)
    x += dd_width
    pdf.line(x, top_line, x, row_y)


# This function prints out the top heading and the column headings of the printed sheets


def PrintHeadings(Site, Event, PlayDate, pdf):
    text = Site + ":  " + Event
    pdf.set_font("Helvetica", size=12)
    pdf.cell(200, 0, txt=text, border=0, ln=1, align="C")

    try:
        workdate = PlayDate[0:6] + "20" + PlayDate[6:8]
        d = datetime.datetime.strptime(workdate, "%d.%m.%Y").date()
        text = d.strftime("%d %B %Y")
    except ValueError:  # e.g. a pbn file with no date
        text = PlayDate
    pdf.set_font("Helvetica", "B", size=18)
    pdf.cell(200, 12, txt=text, border=0, ln=1, align="C")  # cell for play date
    pdf.set_auto_page_break(True, margin=1.0)
    pdf.set_xy(left_margin, top_line + (heading_height / 2))
    for i in range(2):
        pdf.set_font("Helvetica", size=7)
        pdf.cell(
            board_column_width, 0, txt="Board", ln=0, align="C"
        )  # cell for 'Board' heading
        pdf.cell(dealer_column_width, 0, txt="Dealer/Vul", ln=0, align="C")
        pdf.set_font("Helvetica", size=8)
        pdf.cell(hands_width, 0, txt="Hands", ln=0, align="C")
        pdf.cell(HCP_width, 0, txt="HCP", ln=0, align="C")
        pdf.set_font("Helvetica", size=7)
        pdf.cell(dd_width, 0, txt="Double Dummy", ln=0, align="C")


# This function produces the Hands layout from the 'Deal' line in the pbn file


def print_hands(deal, pdf, x_origin, y_origin, seats):
    """seats defines which of NSEW should be printed"""
    # The deal has quote marks ("") at the start and end - remove these
    dealer = deal[0:1]
    deal = deal[2:]  # remove dealer and : from hand deal layout
    hands = deal.split()
    pdf.set_font("Helvetica", size=12)
    # deal is ordered from dealer's hand first.  Sort hands in order N,S,E,W

    sorted_hands = [None] * 4
    if dealer == "N":
        sorted_hands[0] = hands[0]
        sorted_hands[1] = hands[2]
        sorted_hands[2] = hands[1]
        sorted_hands[3] = hands[3]

    if dealer == "E":
        sorted_hands[0] = hands[3]
        sorted_hands[1] = hands[1]
        sorted_hands[2] = hands[0]
        sorted_hands[3] = hands[2]
    if dealer == "S":
        sorted_hands[0] = hands[2]
        sorted_hands[1] = hands[0]
        sorted_hands[2] = hands[3]
        sorted_hands[3] = hands[1]
    if dealer == "W":
        sorted_hands[0] = hands[1]
        sorted_hands[1] = hands[3]
        sorted_hands[2] = hands[2]
        sorted_hands[3] = hands[0]
    # covert seats string "NSEW" or "NE" etc to list of numbers in range 0 - 3
    seat_list = []
    if "N" in seats:
        seat_list.append(0)
    if "S" in seats:
        seat_list.append(1)
    if "E" in seats:
        seat_list.append(2)
    if "W" in seats:
        seat_list.append(3)

    for i in seat_list:
        pdf.set_xy(
            x_origin + board_column_width + dealer_column_width,
            y_origin + (line_separation * i),
        )
        suits = sorted_hands[i].split(".")
        point = " " + points[i] + ": "
        for j in range(4):
            if len(seats) == 4:
                font_size = 9
                symbol_font_size = 9
                symbol_width = 2
                text_width = 2
            else:
                font_size = 12
                symbol_font_size = 16
                symbol_width = 4
                text_width = 3

            if not point == "":  # print out point(N,S,E,W)
                pdf.set_font("Helvetica", size=font_size)
                text = point
                pdf.cell(text_width + 2, line_separation, txt=text, ln=0, align="L")
            # suit symbol
            pdf.set_font("Symbol", size=symbol_font_size)
            text = suit_chars[j]
            # set colour of heart or diamond symbol to red
            if j == 1 or j == 2:
                pdf.set_text_color(255, 0, 0)
            else:
                pdf.set_text_color(0, 0, 0)
            width = symbol_width
            pdf.cell(width, line_separation, txt=text, ln=0, align="L")
            # cards in suit
            pdf.set_font("Helvetica", size=font_size)
            text = suits[j]
            if text == "":
                text = "-"
            width = text_width * len(text)
            pdf.set_text_color(0, 0, 0)
            line = 0
            if j == 3 and i != 3:
                line = 1  # print out 4 suits before a new line
            pdf.cell(width, line_separation, txt=text, ln=line, align="L")
            point = ""
    return sorted_hands


# re-order ddtricks to put NT tricks at end for each player N,E,S,W
def PrintDoubleDummy(ddtricks, pdf, x_origin, y_origin):
    ordered_dd_tricks = [None] * 20
    for i in range(4):
        for j in range(5):
            x = i * 5 + j
            value = ddtricks[x : x + 1]
            if j == 0:
                ordered_dd_tricks[((i + 1) * 5) - 1] = value
            else:
                ordered_dd_tricks[(i * 5) + j - 1] = value
    # output the double dummy section for the board
    dd_origin = (
        x_origin + board_column_width + dealer_column_width + hands_width + HCP_width
    )
    pdf.set_xy(dd_origin, y_origin + 2)
    pdf.set_font("Courier", size=7, style="B")
    pdf.cell(dd_width, 0, txt="    S  H  D  C NT", ln=0, align="C")

    for i in range(4):
        pdf.set_xy(dd_origin, y_origin + ((i + 1) * dd_line_separation) + 1)
        text = " " + points[i]
        for j in range(5):
            char = ordered_dd_tricks[i * 5 + j]
            if char.isalpha():
                value = convert_table1[char]
            else:
                value = " " + char
            text = text + " " + value
        pdf.set_font("Courier", size=7)
        pdf.cell(dd_width, dd_line_separation, txt=text, ln=0, align="C")


# ---------------------------------------------------------------------------
# Second layout: one compass diagram per board (N top, W/E sides, S bottom)
# with the double dummy table, par result and HCP alongside.
# ---------------------------------------------------------------------------
dg_cell_w = 95
dg_cell_h = 64
dg_cols = 2
dg_rows = 4
dg_top = 22
dg_left = 10
dg_line = 4.3
vul_names = {"None": "None", "NS": "N-S", "EW": "E-W", "All": "Both"}
dg_denoms = ["NT", "S", "H", "D", "C"]


def format_par(par):
    """par is the (score, contracts) pair from PBNdds.get_par.
    Returns (score_text, [contract_text, ...]) e.g. ("+990", ["6NT= NS"])."""
    score_str, contracts = par
    parts = score_str.split()
    score = int(parts[1]) if len(parts) > 1 else 0
    score_text = "0" if score == 0 else "%+d" % score
    lines = []
    if ":" in contracts:
        for item in contracts.split(":", 1)[1].split(","):
            bits = item.split()
            if len(bits) != 2:
                continue
            declarer, rest = bits
            digits = "".join(c for c in rest if c.isdigit())
            denom = rest[len(digits):]
            doubled = denom.endswith("x")
            denom = denom.rstrip("x")
            level = digits[-1] if digits else ""
            if doubled:
                lines.append("%s%sx %s" % (level, denom, declarer))
            else:
                lines.append("%s%s= %s" % (level, denom, declarer))
    return score_text, lines


def draw_diagram_hand(pdf, x, y, hand):
    """Draw one hand (S.H.D.C string) as four lines of suit symbol + cards."""
    suits = hand.split(".")
    for j in range(4):
        pdf.set_xy(x, y + j * dg_line)
        pdf.set_font("Symbol", size=9)
        pdf.set_text_color(255, 0, 0) if j in (1, 2) else pdf.set_text_color(0, 0, 0)
        pdf.cell(5, dg_line, txt=suit_chars[j], ln=0, align="L")
        pdf.set_font("Helvetica", size=9)
        pdf.set_text_color(0, 0, 0)
        text = suits[j].replace("T", "10") or "-"
        pdf.cell(20, dg_line, txt=text, ln=0, align="L")


def sort_deal(deal):
    """Return the four hands in the order N,S,E,W from a PBN deal string."""
    dealer = deal[0:1]
    hands = deal[2:].split()
    start = "NESW".index(dealer)
    by_seat = {}
    for k in range(4):
        by_seat["NESW"[(start + k) % 4]] = hands[k]
    return [by_seat["N"], by_seat["S"], by_seat["E"], by_seat["W"]]


def print_diagram_boards(
    heading, deals, dd_data, board_numbers, vulnerables, pars, out_pdf
):
    """Print up to 8 boards on a page in compass layout; adds as many pages as needed.
    vulnerables: 'None','NS','EW' or 'All' for each board.  pars: (score, contracts) or None."""
    per_page = dg_cols * dg_rows
    for first in range(0, len(deals), per_page):
        out_pdf.set_auto_page_break(False)
        out_pdf.add_page()
        out_pdf.set_text_color(0, 0, 0)
        out_pdf.set_font("Helvetica", size=12)
        out_pdf.set_xy(0, 6)
        out_pdf.cell(210, 6, txt=heading["Site"] + ":  " + heading["Event"], align="C", ln=1)
        out_pdf.set_font("Helvetica", "B", size=14)
        try:
            d = datetime.datetime.strptime(
                heading["PlayDate"][0:6] + "20" + heading["PlayDate"][6:8], "%d.%m.%Y"
            )
            date_text = d.strftime("%d %B %Y")
        except ValueError:
            date_text = heading["PlayDate"]
        out_pdf.cell(210, 8, txt=date_text, align="C", ln=1)
        for n in range(min(per_page, len(deals) - first)):
            idx = first + n
            cx = dg_left + (n % dg_cols) * dg_cell_w
            cy = dg_top + (n // dg_cols) * dg_cell_h
            out_pdf.rect(cx, cy, dg_cell_w, dg_cell_h)
            hands = sort_deal(deals[idx])  # N,S,E,W
            draw_diagram_hand(out_pdf, cx + 24, cy + 1, hands[0])
            draw_diagram_hand(out_pdf, cx + 2, cy + 21, hands[3])
            draw_diagram_hand(out_pdf, cx + 46, cy + 21, hands[2])
            draw_diagram_hand(out_pdf, cx + 24, cy + 41.5, hands[1])
            # board number, dealer and vulnerability
            dealer = deals[idx][0:1]
            out_pdf.set_font("Helvetica", "B", size=9)
            out_pdf.set_xy(cx + 2, cy + 1)
            out_pdf.cell(20, 4, txt="Board %d" % board_numbers[idx], ln=0)
            out_pdf.set_font("Helvetica", size=7)
            out_pdf.set_xy(cx + 2, cy + 5)
            out_pdf.cell(20, 3, txt="Dealer " + dealer, ln=0)
            out_pdf.set_xy(cx + 2, cy + 8)
            out_pdf.cell(20, 3, txt="Vul: " + vul_names.get(vulnerables[idx], "?"), ln=0)
            # double dummy table
            tx = cx + 67
            dd = dd_data[idx]
            out_pdf.set_font("Courier", size=7, style="B")
            out_pdf.set_xy(tx, cy + 10)
            out_pdf.cell(6, 4, txt="", ln=0)
            for j, name in enumerate(["NT", "S", "H", "D", "C"]):
                out_pdf.cell(4.4, 4, txt=name, ln=0, align="C")
            for i, seat in enumerate("NSEW"):
                out_pdf.set_xy(tx, cy + 14 + i * 4)
                out_pdf.set_font("Courier", size=7, style="B")
                out_pdf.cell(4, 4, txt=seat, ln=0)
                out_pdf.set_font("Courier", size=7)
                for j in range(5):
                    ch = dd[i * 5 + j]
                    value = convert_table1.get(ch, ch)
                    out_pdf.cell(4.4, 4, txt=value, ln=0, align="R")
            # par
            line_y = cy + 32
            if pars[idx]:
                score_text, contracts = format_par(pars[idx])
                out_pdf.set_font("Helvetica", size=7)
                out_pdf.set_xy(tx, line_y)
                out_pdf.cell(27, 4, txt="Par " + score_text, ln=0)
                for c in contracts:
                    line_y += 3.5
                    out_pdf.set_xy(tx + 2, line_y)
                    out_pdf.cell(25, 4, txt=c, ln=0)
                line_y += 3.5
            # HCP
            hcp = [sum(HCP_values.get(c, 0) for c in h) for h in hands]  # N,S,E,W
            out_pdf.set_font("Helvetica", size=7)
            out_pdf.set_xy(tx, max(line_y + 3, cy + 44))
            out_pdf.cell(
                27, 4, txt="NS: %d+%d=%d HCP" % (hcp[0], hcp[1], hcp[0] + hcp[1]), ln=0
            )
            out_pdf.set_xy(tx, max(line_y + 3, cy + 44) + 4)
            out_pdf.cell(
                27, 4, txt="EW: %d+%d=%d HCP" % (hcp[2], hcp[3], hcp[2] + hcp[3]), ln=0
            )
