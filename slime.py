from collections import namedtuple
import random
import uuid
from datetime import datetime, timedelta
from draw import print_image, generate_slime 

Pet = namedtuple("Pet", ["food", "sleep", "age", "conceived", "born"])
Combat = namedtuple("Combat", ["attack", "defense", "health"])
Genes = namedtuple("Genes", ["suno", "mun", "seli", "telo", "kasi", "kiwen", "ma", "kon"])

class Ko:
    def __init__(self, id, log, pet, combat, genes):
        self.id = id
        self.log = log 
        self.combat = combat
        self.genes = genes

        fixed = []
        for i, attr in enumerate(pet):
            try:
                fixed.append(datetime.strptime(attr, "%Y-%m-%d %H:%M:%S.%f"))
            except:
                fixed.append(attr)
        self.pet = Pet(*fixed) 

    def age(self):
        return ["egg", "baby", "child", "adult"][self.pet.age]

    def name(self):
        genes = self.genes
        if not max(genes):
            name = "ko ala"
        else:
            primary_value, secondary_value = sorted(list(set(genes)), reverse=True)[:2]
            primary = [i for i in genes._fields if getattr(genes, i) == primary_value]
            secondary = [i for i in genes._fields if getattr(genes, i) == secondary_value]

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
            if genes.kon:
                name += " " + colors[genes.kon]

        age = ["kili", "pi lili mute", "lili", "suli"][self.pet.age]
        name += f" ({age})"

        return name

    def stat_sum(self, skill=None):
        match skill:
            case "attack":
                genes = [0, 2]
            case "defense":
                genes = [1, 3]
            case "health":
                genes = [4, 5, 6]
            case _:
                genes = range(8)
        return sum([self.genes[i] for i in genes])

    def draw_slime(self, window, row, col, frame, height, width):
        desaturation = 5 - round(sum(self.genes)/len(self.genes))
        if desaturation == 5:
            color = [50]
        else:
            primary = [i for i in range(8) if self.genes[i] == max(self.genes)]
            color = [i * 5 + desaturation for i in primary]
        grid = generate_slime(age=self.pet.age, frame=frame)
        print_image(grid, window, row+height//2-len(grid)//2, col+width//2-len(grid[0]), color, kon=self.genes.kon, age=self.pet.age)

    def hatch_time(self):
        return (self.stat_sum() + 10) / 50 * timedelta(hours=5)

    def eat_cycle(self):
        return (self.stat_sum() + 40)/80 * timedelta(hours=8)

    @classmethod
    def new(cls):
        newpet = Pet(datetime.now(), datetime.now(), 0, datetime.now(), datetime.now())
        newcombat = Combat(0, 0, 0)
        newgenes = Genes(*[0 for _ in range(8)])
        return Ko(str(uuid.uuid4()), [(datetime.now(), "born")], newpet, newcombat, newgenes)

    @classmethod
    def from_dict(cls, dic):
        obj = Ko(dic["id"], dic["log"], Pet(*dic["pet"]), Combat(*dic["combat"]), Genes(*dic["genes"]))
        return obj

    @classmethod
    def reproduce(cls, parents):
        # genes
        newgenes = [0] * 8
        for parent in parents:
            for i, gene in enumerate(parent.genes):
                newgenes[i] += gene
        newgenes = [round(i/len(parents)) for i in newgenes]
        
        # mutation
        mutation_chance = 1 - 0.75 ** len(parents)
        for i, gene in enumerate(newgenes):
            if random.random() < mutation_chance:
                upwards = 1 - 0.1 * gene
                upwards = min(1, upwards + newgenes[-1] * 0.05)
                if random.random() < upwards:
                    newgenes[i] = min(newgenes[i] + 1, 5)
                else:
                    newgenes[i] = max(newgenes[i] - 1, 0)

        ko = Ko.new()
        ko.genes = Genes(*newgenes)
        return ko
