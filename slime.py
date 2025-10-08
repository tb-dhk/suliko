import random
import uuid
import json
from datetime import datetime, timedelta
from draw import print_image, generate_slime

def serializable(x):
    try:
        return x.__dict__
    except:
        return str(x)

def load_data():
    try:
        data = json.load(open("data.json", "r"))
    except:
        return {}
    else:
        for ko_id in data["ko"]:
            data["ko"][ko_id] = Ko.from_dict(data["ko"][ko_id])
        return data

def mutator(func):
    def wrapper(self, *args, **kwargs):
        data = load_data()
        func(self, *args, **kwargs)
        data["ko"][self.id] = vars(self)
        json.dump(data, open("data.json", "w"), default=serializable, indent=4)
    return wrapper

class Ko:
    def __init__(self, id, log, pet, combat, genes):
        self.id = id
        self.log = log
        self.combat = combat  # dict
        self.genes = genes    # dict

        # convert pet date strings to datetime where applicable
        fixed = {}
        for k, v in pet.items():
            try:
                fixed[k] = datetime.strptime(v, "%Y-%m-%d %H:%M:%S.%f")
            except:
                fixed[k] = v
        self.pet = fixed

    def age(self):
        return ["egg", "baby", "child", "adult"][self.pet["age"]]

    def name(self):
        genes = self.genes
        values = list(genes.values())
        if not max(values[:7]):
            name = "ko ala"
        elif min(values[:7]) == 5:
            name = "ko ale"
        else:
            unique_values = sorted(list(set(values[:7])), reverse=True)
            primary_value = unique_values[0]
            secondary_value = unique_values[1] if len(unique_values) > 1 else 0

            primary = [k for k, v in genes.items() if v == primary_value]
            secondary = [k for k, v in genes.items() if v == secondary_value]

            name = "ko"
            if len(primary) > 2:
                name += " mute"
            elif len(primary) == 2:
                name += " " + "-".join(primary)
            else:
                name += " " + primary[0]

            if len(secondary) == 1:
                name += f" ({secondary[0]})"

            colors = ["", "pimeja", "loje", "laso", "jelo", "walo"]
            if genes["kon"]:
                name += " " + colors[genes["kon"]]

        age = ["kili", "pi lili mute", "lili", "suli"][self.pet["age"]]
        name += f" ({age})"
        return name

    def stat_sum(self, skill=None):
        match skill:
            case "attack":
                indices = ["suno", "seli"]
            case "defense":
                indices = ["mun", "telo"]
            case "health":
                indices = ["kasi", "kiwen", "ma"]
            case _:
                indices = list(self.genes.keys())
        return sum([self.genes[i] for i in indices])

    def draw_slime(self, window, row, col, frame, height, width):
        desaturation = 5 - round(sum(list(self.genes.values())[:7]) / len(self.genes))
        if desaturation == 5:
            color = [50]
        else:
            max_val = max(list(self.genes.values())[:7])
            primary = [i for i, v in enumerate(self.genes.values()) if v == max_val]
            color = [i * 5 + desaturation for i in primary]

        grid = generate_slime(age=self.pet["age"], frame=frame)
        print_image(
            grid,
            window,
            row + height // 2 - len(grid) // 2,
            col + width // 2 - len(grid[0]),
            color,
            kon=self.genes["kon"],
            age=self.pet["age"],
        )

    def hatch_time(self):
        return (self.stat_sum() + 10) / 50 * timedelta(hours=5)

    def eat_cycle(self):
        return (self.stat_sum() + 40) / 80 * timedelta(hours=8)

    @mutator
    def hatch(self):
        self.pet["born"] = datetime.now()
        self.pet["age"] = 1

    @mutator
    def feed(self):
        if datetime.now() > self.pet["last_fed"] + self.eat_cycle():
            self.pet["last_fed"] = datetime.now()
            self.pet["fed_count"] += 1

    @mutator
    def sleep(self):
        if datetime.now() > self.pet["last_slept"] + timedelta(hours=16):
            self.pet["last_slept"] = datetime.now()
            self.pet["asleep"] = True
            if self.pet["fed_count"] == 5:
                self.pet["age_up"] = True

    @mutator
    def wake(self):
        if datetime.now() > self.pet["last_slept"] + timedelta(hours=8):
            self.pet["last_slept"] = datetime.now()
            self.pet["asleep"] = False

    @classmethod
    def new(cls):
        newpet = {
            "last_fed": datetime.now(),
            "fed_count": 0,
            "last_slept": datetime.now(),
            "asleep": False,
            "age": 0,
            "conceived": datetime.now() - timedelta(hours=1),
            "born": None,
            "age_up": False
        }
        newcombat = {"attack": 0, "defense": 0, "health": 0}
        newgenes = {
            "suno": 0,
            "mun": 0,
            "seli": 0,
            "telo": 0,
            "kasi": 0,
            "kiwen": 0,
            "ma": 0,
            "kon": 0,
        }
        return Ko(str(uuid.uuid4()), [(datetime.now(), "born")], newpet, newcombat, newgenes)

    @classmethod
    def from_dict(cls, dic):
        obj = Ko(
            dic["id"],
            dic["log"],
            dic["pet"],
            dic["combat"],
            dic["genes"],
        )
        return obj

    @classmethod
    def reproduce(cls, parents):
        # average genes
        keys = list(parents[0].genes.keys())
        newgenes = {k: 0 for k in keys}
        for parent in parents:
            for k, v in parent.genes.items():
                newgenes[k] += v
        for k in newgenes:
            newgenes[k] = round(newgenes[k] / len(parents))

        # mutation
        mutation_chance = 1 - 0.75 ** len(parents)
        for k in newgenes:
            if random.random() < mutation_chance:
                gene = newgenes[k]
                upwards = 1 - 0.1 * gene
                upwards = min(1, upwards + newgenes["kon"] * 0.05)
                if random.random() < upwards:
                    newgenes[k] = min(gene + 1, 5)
                else:
                    newgenes[k] = max(gene - 1, 0)

        ko = Ko.new()
        ko.genes = newgenes
        return ko
