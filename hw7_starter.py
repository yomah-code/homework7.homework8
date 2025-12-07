# Name: Katia Hemphill
# Student ID: 47379841
# Email: katiah@umich.edu
# List who you have worked with on this homework: Myself
# List any AI tool (e.g. ChatGPT, GitHub Copilot): ChatGPT


import unittest
import sqlite3
import json
import os

def read_data_from_file(filename):
    full_path = os.path.join(os.path.dirname(__file__), filename)
    f = open(full_path)
    file_data = f.read()
    f.close()
    json_data = json.loads(file_data)
    return json_data


def set_up_database(db_name):
    path = os.path.dirname(os.path.abspath(__file__))
    conn = sqlite3.connect(path + "/" + db_name)
    cur = conn.cursor()
    return cur, conn


def set_up_types_table(data, cur, conn):
    type_list = []
    for pokemon in data:
        pokemon_type = pokemon["type"][0]
        if pokemon_type not in type_list:
            type_list.append(pokemon_type)
        if len(pokemon["type"]) > 1:
            pokemon_type = pokemon["type"][1]
            if pokemon_type not in type_list:
                type_list.append(pokemon_type)
    cur.execute(
        "CREATE TABLE IF NOT EXISTS Types (id INTEGER PRIMARY KEY, type TEXT UNIQUE)"
    )
    for i in range(len(type_list)):
        cur.execute(
            "INSERT OR IGNORE INTO Types (id,type) VALUES (?,?)", (i,
                                                                   type_list[i])
        )
    conn.commit()


#############################################################################
####### START HERE, DO NOT CHANGE THE CODE FROM THE ABOVE FUNCTIONS ########
#############################################################################

def creating_pokemon_table(data, cur, conn):
    # 1. Create the Pokemon table with 10 required columns
    cur.execute("""
        CREATE TABLE IF NOT EXISTS Pokemon (
            pokemon_id INTEGER PRIMARY KEY,
            name TEXT,
            type1_id INTEGER,
            type2_id INTEGER,
            health_points INTEGER,
            speed INTEGER,
            attack INTEGER,
            spl_attack INTEGER,
            defense INTEGER,
            spl_defense INTEGER
        )
    """)

    # 2. Loop through the list of pokemon dictionaries
    for pokemon in data:

        # basic values
        pokemon_id = pokemon["id"]
        name = pokemon["name"]

        # ---- 3. Get type1_id and type2_id from Types table ----
        types = pokemon["type"]

        # type1 always exists
        cur.execute("SELECT id FROM Types WHERE type = ?", (types[0],))
        type1_id = cur.fetchone()[0]

        # type2 may NOT exist
        if len(types) > 1:
            cur.execute("SELECT id FROM Types WHERE type = ?", (types[1],))
            type2_id = cur.fetchone()[0]
        else:
            type2_id = None

        # ---- 4. Extract stats from the “base” dictionary ----
        stats = pokemon["stats"]
        hp = stats["hp"]
        speed = stats["speed"]
        attack = stats["attack"]
        spl_attack = stats["special-attack"]
        defense = stats ["defense"]
        spl_defense = stats ["special-defense"]

        # ---- 5. Insert row into Pokemon table ----
        cur.execute("""
            INSERT OR IGNORE INTO Pokemon
            VALUES (?,?,?,?,?,?,?,?,?,?)
        """, (
            pokemon_id, name, type1_id, type2_id,
            hp, speed, attack, spl_attack, defense, spl_defense
        ))

    conn.commit()

def pokemon_by_defense_range(defense_min, defense_max, cur):
    query = """
        SELECT pokemon_id, name, defense
        FROM Pokemon
        WHERE defense >= ? AND defense <= ?
    """
    cur.execute(query, (defense_min, defense_max))
    return cur.fetchall()


def balanced_pokemon_above_health(health_min, cur):
    query = """
        SELECT pokemon_id, name, attack, spl_attack, health_points
        FROM Pokemon
        WHERE attack = spl_attack
            AND health_points >= ?
        ORDER BY pokemon_id
    """
    cur.execute(query, (health_min,))
    return cur.fetchall()


def pokemon_defense_difference_above(defense_difference, cur):
    query = """
        SELECT name, defense, spl_defense, (spl_defense - defense) AS diff
        FROM Pokemon
        WHERE (spl_defense - defense) > ?
        ORDER BY pokemon_id
    """
    cur.execute(query, (defense_difference,))
    return cur.fetchall()

def pokemon_by_type(type_value, cur):
    query = """
        SELECT P.pokemon_id, P.name, T1.type, T2.type
        FROM Pokemon AS P
        JOIN Types AS T1 ON P.type1_id = T1.id
        LEFT JOIN Types AS T2 ON P.type2_id = T2.id
        WHERE T1.type = ? OR T2.type = ?
        ORDER BY P.pokemon_id
    """
    cur.execute(query, (type_value, type_value))
    return cur.fetchall()


def fastest_pokemon_of_type(type, cur):
    # Step 1: Find the maximum speed for all Pokémon of this type
    query_max = """
        SELECT MAX(P.speed)
        FROM Pokemon AS P
        JOIN Types AS T1 ON P.type1_id = T1.id
        LEFT JOIN Types AS T2 ON P.type2_id = T2.id
        WHERE T1.type = ? OR T2.type = ?
    """

    cur.execute(query_max, (type_value, type_value))
    max_speed = cur.fetchone()[0]

    # Step 2: Retrieve all Pokémon with that speed
    query = """
        SELECT P.name, ? AS type, P.speed
        FROM Pokemon AS P
        JOIN Types AS T1 ON P.type1_id = T1.id
        LEFT JOIN Types AS T2 ON P.type2_id = T2.id
        WHERE (T1.type = ? OR T2.type = ?)
          AND P.speed = ?
        ORDER BY P.name
    """

    cur.execute(query, (type_value, type_value, type_value, max_speed))
    return cur.fetchall()

def pokemon_HP_above_speed_attack(hp_min, cur):
    query = """
        SELECT pokemon_id, name, health_points, speed, attack
        FROM Pokemon
        WHERE health_points >= ?
          AND speed >= attack
        ORDER BY pokemon_id
    """

    cur.execute(query, (hp_min,))
    return cur.fetchall()



### DO NOT CHANGE TEST CASES ###
class TestAllMethods(unittest.TestCase):
    def setUp(self):
        path = os.path.dirname(os.path.abspath(__file__))
        self.conn = sqlite3.connect(path + "/" + "pokemon.db")
        self.cur = self.conn.cursor()
        self.data = read_data_from_file("pokemon.json")
        self.firstPokemon = (0, 'bulbasaur', 0, 1, 45, 45, 49, 65, 49, 65)
        self.lastPokemon = (499, 'emboar', 2, 10, 110, 65, 123, 100, 65, 65)
        self.randPokemon1 = (418, "floatzel", 4, None, 85, 115, 105, 85, 55, 50)
        self.randPokemon2 = (260, "poochyena", 17, None, 35, 35, 55, 30, 35, 30)

    def test_pokemon_table(self):
        self.cur.execute("SELECT * from Pokemon")
        pokemon_list = self.cur.fetchall()
        print(pokemon_list)
        self.assertEqual(len(pokemon_list), 500)
        self.assertEqual(len(pokemon_list[0]), 10)
        self.assertIs(type(pokemon_list[0][0]), int)
        self.assertIs(type(pokemon_list[0][1]), str)
        self.assertIs(type(pokemon_list[0][2]), int)
        self.assertIs(type(pokemon_list[0][3]), int)
        self.assertTrue(pokemon_list[3][3] is None)
        self.assertIs(type(pokemon_list[0][4]), int)
        self.assertIs(type(pokemon_list[0][5]), int)
        self.assertIs(type(pokemon_list[0][6]), int)
        self.assertIs(type(pokemon_list[0][7]), int)
        self.assertIs(type(pokemon_list[0][8]), int)
        self.assertIs(type(pokemon_list[0][9]), int)
        self.assertEqual(pokemon_list[0], self.firstPokemon)
        self.assertEqual(pokemon_list[-1], self.lastPokemon)
        self.assertEqual(pokemon_list[418], self.randPokemon1)
        self.assertEqual(pokemon_list[260], self.randPokemon2)


    def test_pokemon_by_defense_range(self):
        x = pokemon_by_defense_range(40, 55, self.cur)
        self.assertEqual(len(x), 131)
        self.assertEqual(len(x[0]), 3)
        self.assertEqual(x[0], (0, 'bulbasaur', 49))
        self.assertEqual(x[1], (3, 'charmander', 43))
        self.assertEqual(x[-1], (498, 'pignite', 55))

        y = pokemon_by_defense_range(100, 200, self.cur)
        self.assertEqual(len(y), 85)
        self.assertEqual(len(y[0]), 3)
        self.assertEqual(y[0], (8, 'blastoise', 100))
        self.assertEqual(y[1], (27, 'sandslash', 110))
        self.assertEqual(y[-1], (493, 'victini', 100))


    def test_balanced_pokemon_above_health(self):
        x = balanced_pokemon_above_health(40, self.cur)
        self.assertEqual(len(x), 79)
        self.assertEqual(len(x[0]), 5)
        self.assertEqual(x[0], (13, 'kakuna', 25, 25, 45))
        self.assertEqual(x[1], (25, 'raichu', 90, 90, 60))
        self.assertEqual(x[-1], (496,'serperior', 75, 75, 75))

        y = balanced_pokemon_above_health(95, self.cur)
        self.assertEqual(len(y), 18)
        self.assertEqual(len(y[0]), 5)
        self.assertEqual(y[0], (38, 'jigglypuff', 45, 45, 115))
        self.assertEqual(y[1], (130, 'lapras', 85, 85, 130))
        self.assertEqual(y[-1], (493, 'victini', 100, 100, 100))


    def test_pokemon_defense_difference_aboveself(self):
        x= pokemon_defense_difference_above(15, self.cur)
        self.assertEqual(len(x), 100)
        self.assertEqual(len(x[0]), 4)
        self.assertEqual(x[0], ('bulbasaur', 49, 65, 16))
        self.assertEqual(x[1], ('ivysaur', 63, 80, 17))
        self.assertEqual(x[-1], ('palkia', 100, 120, 20))

        y = pokemon_defense_difference_above(35, self.cur)
        self.assertEqual(len(y), 36)
        self.assertEqual(len(y[0]), 4)
        self.assertEqual(y[0], ('beedrill', 40, 80, 40))
        self.assertEqual(y[1], ('abra', 15, 55, 40))
        self.assertEqual(y[-1], ('gallade', 65, 115, 50))


    def test_pokemon_by_type(self):
        x = pokemon_by_type("grass", self.cur)
        self.assertEqual(len(x), 58)
        self.assertEqual(len(x[0]), 4)
        self.assertEqual(x[0], (0, "bulbasaur", "grass", "poison"))
        self.assertEqual(x[-1], (496, "serperior", "grass", None))

        y = pokemon_by_type("water", self.cur)
        self.assertEqual(len(y), 92)
        self.assertEqual(len(y[0]), 4)
        self.assertEqual(y[0], (6, "squirtle", "water", None))
        self.assertEqual(y[-1], (489, "manaphy", "water", None))


    ### UNCOMMENT TEST CASES BELOW FOR EXTRA CREDIT ###

def test_get_fastest_pokemon_of_type(self):
    x = fastest_pokemon_of_type("fire", self.cur)
    self.assertEqual(len(x), 1)
    self.assertEqual(len(x[0]), 3)
    self.assertEqual(x[0], ("infernape", "fire", 108))

    y = fastest_pokemon_of_type("water", self.cur)
    self.assertEqual(len(y), 2)
    self.assertEqual(len(y[0]), 3)
    self.assertEqual(y[0], ('floatzel', 'water', 115))
    self.assertEqual(y[1], ('starmie', 'water', 115))

    z = fastest_pokemon_of_type("ice", self.cur)
    self.assertEqual(len(z), 1)
    self.assertEqual(len(z[0]), 3)
    self.assertEqual(z[0], ('weavile', 'ice', 125))
        
    a = fastest_pokemon_of_type("dark", self.cur)
    self.assertEqual(len(a), 2)
    self.assertEqual(len(a[0]), 3)
    self.assertEqual(a[1], ('weavile', 'dark', 125))


def main():
    json_data = read_data_from_file("pokemon.json")
    cur, conn = set_up_database("pokemon.db")
    set_up_types_table(json_data, cur, conn)
    creating_pokemon_table(json_data, cur, conn)
    conn.close()
    # FEEL FREE TO USE THIS SPACE TO TEST OUT YOUR FUNCTIONS


if __name__ == "__main__":
    main()

    unittest.main(verbosity=2)

