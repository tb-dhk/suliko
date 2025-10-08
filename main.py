import curses
import time
import json
import math
from datetime import datetime, timedelta

from slime import Ko, load_data, serializable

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

GRID_SQ_HEIGHT = 30
GRID_SQ_WIDTH = 60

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
    return list(load_data()["ko"].values()) 

def lighten(color):
    return tuple(int(255 - (255-i) * 4/5) for i in color)

def darken(color):
    return tuple(int(i * 4/5) for i in color)

def desaturate(color, times):
    return tuple(int(127 - (127-i) * (1 - times/5)) for i in color)

def init_color(num, *args):
    curses.init_color(num, *[round(i/255*1000) for i in args])

def parse_time(diff):
    if diff < timedelta(minutes=1):
        number = f"{diff.seconds}s"
    elif diff < timedelta(hours=1):
        number = f"{diff.seconds % 3600 // 60}m"
    elif diff < timedelta(days=1):
        number = f"{diff.seconds // 3600}h"
    else:
        number = f"{diff.days}d"
    return number

def relative_time(time1, time2=None):
    now = datetime.now()
    
    # helper to format one timestamp relative to now
    def single_rel(t):
        if t < now:
            diff = now - t
            return f"{parse_time(diff)} ago", -1
        else:
            diff = t - now
            return f"in {parse_time(diff)}", 1

    if time2 is None:
        text, _ = single_rel(time1)
        return text

    # both provided — order them chronologically
    t_early, t_late = sorted([time1, time2])

    text1, dir1 = single_rel(t_early)
    text2, dir2 = single_rel(t_late)

    # same side of "now" (both past or both future)
    if dir1 == dir2:
        # both in the past → just return the later one
        if dir1 == -1:
            return text2
        # both in the future → show the range
        else:
            return f"{text1} - {text2[3:]}"

    # one before and one after now
    return "now"

def draw_body(window, current_tab, current_row, current_col, frame, page):
    match current_tab:
        case 0:
            # each square is 50x25, starts from (2, 2)
            kos = all_ko()

            rows = (curses.LINES - 10) // GRID_SQ_HEIGHT
            cols = (curses.COLS - 10) // GRID_SQ_WIDTH
            cap = rows * cols

            no_pages = math.ceil(len(kos) / cap)
            nav = f"< page {page+1} of {no_pages} >"
            window.addstr(curses.LINES - 4, (curses.COLS - len(nav)) // 2, nav)

            draw_height = 15

            for i, ko in enumerate(kos[cap*page:cap*(page+1)]):
                start_row = GRID_SQ_HEIGHT * (i // rows) + 4
                start_col = GRID_SQ_WIDTH * (i % cols) + 4

                if (i // rows) == current_row and (i % cols) == current_col:
                    window.addstr(start_row, start_col, "┌")
                    window.addstr(start_row, start_col+GRID_SQ_WIDTH, "┐")
                    window.addstr(start_row+GRID_SQ_HEIGHT, start_col, "└")
                    window.addstr(start_row+GRID_SQ_HEIGHT, start_col+GRID_SQ_WIDTH, "┘")

                # draw the slime + name
                ko.draw_slime(window, start_row + 1, start_col, frame, draw_height, GRID_SQ_WIDTH)

                name = ko.name()
                window.addstr(start_row + draw_height + 3, start_col + (GRID_SQ_WIDTH - len(name)) // 2, name)

                # metrics
                bottom_row = start_row + draw_height + 12
                window.addstr(bottom_row, start_col + 2, "age", curses.A_BOLD)
                window.addstr(bottom_row + 1, start_col + 2, ko.age())

                if ko.pet["age"]:
                    window.addstr(bottom_row, start_col + 17, "born", curses.A_BOLD)
                    window.addstr(bottom_row + 1, start_col + 17, relative_time(ko.pet["born"]))
                    window.clrtoeol()

                    if frame % 50 < 25:
                        labels = ["sleeping since"] if ko.pet["asleep"] else ["last eaten", "last slept"]
                        data = [relative_time(ko.pet["last_fed"]), relative_time(ko.pet["last_slept"])]
                    else:
                        labels = ["wake"] if ko.pet["asleep"] else ["feed", "sleep"]
                        next_feed = ko.pet["last_fed"] + ko.eat_cycle()
                        next_sleep = ko.pet["last_slept"] + timedelta(hours=16)
                        data = [relative_time(next_sleep)] if ko.pet["asleep"] else [
                            relative_time(next_feed, next_feed + timedelta(hours=4)), 
                            relative_time(next_sleep, next_sleep + timedelta(hours=8))
                        ]
                else:
                    if frame % 50 < 25:
                        labels = ["conceived"]
                        data = [relative_time(ko.pet["conceived"])]
                    else:
                        labels = ["hatchable"]
                        data = [relative_time(ko.pet["conceived"] + ko.hatch_time())]

                for j in range(len(labels)):
                    row = start_row + draw_height + 7
                    window.addstr(row, start_col + j * 15 + 2, labels[j], curses.A_BOLD)
                    window.clrtoeol()
                    window.addstr(row + 1, start_col + j * 15 + 2, str(data[j]))
                    window.clrtoeol()

                    for j in range(3):
                        row = start_row + draw_height + j + 4

                genes = "日月火水木金土气"

                gene_bottom_row = start_row + draw_height + 13
                gene_start_col = start_col + 35
                for j, gene in enumerate(genes):
                    window.addstr(gene_bottom_row, gene_start_col + j * 3, gene, curses.color_pair(100 + 15 * j) | curses.A_REVERSE)
                    gene_name = list(ko.genes.keys())[j]
                    for k in range(ko.genes[gene_name]):
                        window.addstr(gene_bottom_row - k - 2, gene_start_col + j * 3, "  ", curses.color_pair(100 + 15 * j))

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

    curses.init_pair(3, curses.COLOR_RED, curses.COLOR_BLACK)
    curses.init_pair(4, curses.COLOR_GREEN, curses.COLOR_BLACK)

    frame = 0

    # navigation
    tabs = ["suli", "kili"]
    current_tab = 0
    current_row = 0
    current_col = 0
    page = 0

    while True:
        # draw
        stdscr.chgat(0, 0, curses.COLS, curses.A_REVERSE)
        for i, tab in enumerate(tabs):
            start = sum([len(t) for t in tabs[:i]]) + 4 * i + 1
            stdscr.addstr(0, start, " " + tab + "ko ", curses.A_NORMAL if i == current_tab else curses.A_REVERSE)
            stdscr.chgat(0, start + len(tab) + 1, 2, curses.A_UNDERLINE | (curses.A_NORMAL if i == current_tab else curses.A_REVERSE))

        stdscr.addstr(curses.LINES - 2, 0, "press ? for commands")

        draw_body(stdscr, current_tab, current_row, current_col, frame, page)

        stdscr.refresh()

        # handle input
        if current_tab == 0:
            rows = (curses.LINES - 10) // GRID_SQ_HEIGHT
            cols = (curses.COLS - 10) // GRID_SQ_WIDTH
            pages = math.ceil(len(all_ko()) / (rows * cols))
            selected = all_ko()[page*(rows*cols) + current_row*cols + current_col]
        else:
            rows = cols = pages = 1
            selected = None

        if current_tab == 0:
            if selected.pet["age_up"]:
                message = "this ko is ready to age up!"
                color = 4 
            elif selected.pet["fed_count"] == 5:
                message = "this ko can age up soon! let it sleep for at least 12 hours to age up!"
                color = 4
            elif datetime.now() > selected.pet["last_fed"] + selected.eat_cycle():
                message = "this ko is hungry! press f to feed it!"
                color = 3
            elif datetime.now() > selected.pet["last_slept"] + timedelta(hours=16):
                message = "this ko is sleepy!"
                color = 3
            else:
                message = "this ko is happy!"
                color = 4
        stdscr.addstr(curses.LINES-1, 0, message, color)

        key = stdscr.getch()
        if key and key != -1:
            match chr(key):
                case "q":
                    break
                case "1" | "2":
                    current_tab = int(chr(key)) - 1

                # grid navigation
                case "w":
                    current_row = max(current_row - 1, 0)
                case "s":
                    current_row = min(current_row + 1, rows - 1)
                case "a":
                    current_col = max(current_col - 1, 0)
                case "d":
                    current_col = min(current_col + 1, cols - 1)

                # pet care
                case "h":
                    if current_tab == 0:
                        selected.hatch()
                case "f":
                    if current_tab == 0:
                        selected.feed()
                case "l":
                    if current_tab == 0:
                        selected.sleep()
                case "w":
                    if current_tab == 0:
                        selected.wake()

                case _:
                    match key:
                        case curses.KEY_RESIZE:
                            stdscr.clear()

                        # pages navigation
                        case curses.KEY_UP:
                            page = 0
                        case curses.KEY_DOWN:
                            page = pages - 1
                        case curses.KEY_LEFT:
                            page = max(page - 1, 0)
                        case curses.KEY_RIGHT:
                            page = min(page + 1, pages - 1)

            stdscr.clear()

        time.sleep(1/60)
        frame += 1

if __name__ == "__main__":
    curses.wrapper(main)
