import curses
import time
import json
import math
from datetime import datetime, timedelta

from slime import Ko

COLORS = {
    "suno": (255, 211, 5),
    "mun": (76, 85, 252),
    "seli": (247, 60, 5),
    "telo": (0, 127, 255),
    "kasi": (64, 184, 17),
    "kiwen": (204, 204, 204),
    "ma": (255, 174, 23),
    "kon": (253, 184, 255)
}

def serializable(x):
    try:
        return x.__dict__
    except:
        return str(x)

def setup():
    try:
        data = json.load(open("data.json", "r"))
    except:
        data = {} 
    finally:
        if data == {}:
            data["ko"] = {}
            new = Ko.new()
            data["ko"][new.id] = vars(new)
            json.dump(data, open("data.json", "w"), default=serializable, indent=4)

def all_ko():
    try:
        data = json.load(open("data.json", "r"))["ko"]
    except:
        return []
    else:
        return [Ko.from_dict(ko) for ko in data.values()]

def lighten(color):
    return tuple(int(255 - (255-i) * 4/5) for i in color)

def darken(color):
    return tuple(int(i * 4/5) for i in color)

def desaturate(color, times):
    return tuple(int(127 - (127-i) * (1 - times/5)) for i in color)

def init_color(num, *args):
    curses.init_color(num, *[round(i/255*1000) for i in args])

def relative_time(time):
    negative = time < datetime.now()
    
    if negative:
        diff = datetime.now() - time
    else:
        diff = time - datetime.now()
        
    if diff < timedelta(minutes=1):
        number = f"{diff.seconds}s"
    elif diff < timedelta(hours=1):
        number = f"{diff.seconds % 3600 // 60}m"
    elif diff < timedelta(days=1):
        number = f"{diff.seconds // 3600}h"
    else:
        number = f"{diff.days}d"

    return f"{number} ago" if negative else f"in {number}"

def draw_body(window, tab, frame, page):
    match tab:
        case 0:
            # each square is 50x25, starts from (2, 2)
            height = 25
            width = 50

            rows = curses.LINES // height
            cols = curses.COLS // width
            kos = all_ko()

            cap = rows * cols
            draw_height = 15

            for i, ko in enumerate(kos[cap*(page-1):cap*page]):
                start_row = height * (i // rows) + 2
                start_col = width * (i % cols) + 2

                window.addstr(start_row, start_col, "┌")
                window.addstr(start_row, start_col+width, "┐")
                window.addstr(start_row+height, start_col, "└")
                window.addstr(start_row+height, start_col+width, "┘")

                # draw the slime + name
                ko.draw_slime(window, start_row + 1, start_col, frame, draw_height, width)

                name = ko.name()
                window.addstr(start_row + draw_height + 2, start_col + (width - len(name)) // 2, name)

                # metrics
                window.addstr(start_row + draw_height + 7, start_col + 2, "age", curses.A_BOLD)
                window.addstr(start_row + draw_height + 8, start_col + 2, ko.age())

                if ko.pet.age:
                    window.addstr(start_row + draw_height + 7, start_col + 14, "born", curses.A_BOLD)
                    window.addstr(start_row + draw_height + 8, start_col + 14, relative_time(ko.pet.born))

                    if frame % 50 < 25:
                        labels = ["last eaten", "last slept"]
                        data = [relative_time(ko.pet.food), relative_time(ko.pet.sleep)]
                    else:
                        labels = ["feed", "sleep"]
                        data = [relative_time(ko.pet.food + ko.eat_cycle()), relative_time(ko.pet.sleep + timedelta(hours=16))]
                else:
                    if frame % 50 < 25:
                        labels = ["conceived"]
                        data = [relative_time(ko.pet.conceived)]
                    else:
                        labels = ["hatchable"]
                        data = [relative_time(ko.pet.conceived + ko.hatch_time())]

                for j in range(len(labels)):
                    row = start_row + draw_height + 4
                    window.addstr(row, start_col + j * 12 + 2, labels[j], curses.A_BOLD)
                    window.clrtoeol()
                    window.addstr(row + 1, start_col + j * 12 + 2, str(data[j]))
                    window.clrtoeol()

                    for j in range(3):
                        row = start_row + draw_height + j + 4

                genes = "日月火水木金土气"

                for j, gene in enumerate(genes):
                    window.addstr(start_row + draw_height + 9, start_col + j * 3 + 26, gene, curses.color_pair(100 + 15 * j) | curses.A_REVERSE)
                    for k in range(ko.genes[j]):
                        window.addstr(start_row + draw_height + 8 - k, start_col + j * 3 + 26, "  ", curses.color_pair(100 + 15 * j))

            no_pages = math.ceil(len(kos) / cap)
            nav = f"< page {page} of {no_pages} >"
            window.addstr(curses.LINES-1, (curses.COLS - len(nav)) // 2, nav)

def main(stdscr):
    setup() 

    # clear and initialize
    curses.curs_set(0)  # hide cursor
    stdscr.nodelay(True)  # make getch() non-blocking
    stdscr.timeout(100)  # refresh every 100 ms

    # color setup
    curses.start_color()
    for i in range(16):
        curses.init_pair(i+10, 0, i)

    init_color(50, 127, 127, 127)
    init_color(51, *lighten((127, 127, 127)))
    init_color(52, *darken((127, 127, 127)))

    for i in range(3):
        curses.init_pair(250 + i, 0, 50 + i)

    for i, key in enumerate(COLORS):
        for j in range(5):
            init_color(100 + i * 15 + j * 3, *desaturate(COLORS[key], j))
            init_color(100 + i * 15 + j * 3 + 1, *lighten(desaturate(COLORS[key], j)))
            init_color(100 + i * 15 + j * 3 + 2, *darken(desaturate(COLORS[key], j)))

    curses.init_pair(1, curses.COLOR_WHITE, curses.COLOR_BLACK)
    curses.init_pair(2, curses.COLOR_BLACK, curses.COLOR_WHITE)
    for i in range(100, 100 + len(COLORS) * 15):
        curses.init_pair(i, curses.COLOR_BLACK, i)

    frame = 0

    # navigation
    tabs = ["suli", "kili"]
    current_tab = 0
    page = 1

    while True:
        # draw
        stdscr.chgat(0, 0, curses.COLS, curses.A_REVERSE)
        for i, tab in enumerate(tabs):
            start = sum([len(t) for t in tabs[:i]]) + 4 * i + 1
            stdscr.addstr(0, start, " " + tab + "ko ", curses.A_NORMAL if i == current_tab else curses.A_REVERSE)
            stdscr.chgat(0, start + len(tab) + 1, 2, curses.A_UNDERLINE | (curses.A_NORMAL if i == current_tab else curses.A_REVERSE))

        draw_body(stdscr, current_tab, frame, page)

        stdscr.refresh()

        # handle input
        key = stdscr.getch()
        if key and key != -1:
            match chr(key):
                case "q":
                    break
                case "1" | "2":
                    current_tab = int(chr(key)) - 1
                    stdscr.clear()
                case _:
                    if key == curses.KEY_RESIZE:
                        stdscr.clear()

        time.sleep(1/60)
        frame += 1

if __name__ == "__main__":
    curses.wrapper(main)
