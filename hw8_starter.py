# Name: Katia Hemphill
# Student ID: 47379841
# Email: katiah@umich.edu
# List who you have worked with on this homework: myself
# List any AI tool (e.g. ChatGPT, GitHub Copilot): chat

import sqlite3
import matplotlib.pyplot as plt
import unittest
import os
import shutil
import re


def clean_tracks(db) -> None:
    conn = sqlite3.connect(db)
    cur = conn.cursor()

    # 1) Convert song_length to minutes
    cur.execute("""
        UPDATE tracks
        SET song_length = ROUND(song_length / 60.0, 2)
    """)

    # 2) Delete tracks where album_id is NULL
    cur.execute("""
        DELETE FROM tracks
        WHERE album_id IS NULL
    """)

    conn.commit()
    conn.close()


def fix_charli_xcx_name(db) -> None:
    conn = sqlite3.connect(db)
    cur = conn.cursor()

    # Get all possible "Charli XCX" variations (uppercase/lowercase)
    cur.execute("""
        SELECT id FROM artists
        WHERE name LIKE 'Charli%XCX'
           OR name LIKE 'Charli%xCx'
           OR name LIKE 'Charli%xcx'
    """)
    artist_ids = [row[0] for row in cur.fetchall()]

    if not artist_ids:
        conn.close()
        return

    # Identify correct and incorrect versions
    # Correct version (lowercase)
    cur.execute("SELECT id FROM artists WHERE name = 'Charli xcx'")
    row = cur.fetchone()

    if row:
        correct_id = row[0]
    else:
        # Insert correct version if missing
        cur.execute("INSERT INTO artists (name) VALUES ('Charli xcx')")
        correct_id = cur.lastrowid

    # Old artist entries (everything except correct_id)
    old_ids = [aid for aid in artist_ids if aid != correct_id]

    if not old_ids:
        conn.commit()
        conn.close()
        return

    old_id = old_ids[0]  # Should only be one incorrect entry

    # Fetch albums belonging to the old artist
    cur.execute("SELECT id, name FROM albums WHERE artist_id = ?", (old_id,))
    old_albums = cur.fetchall()

    for album_id, album_name in old_albums:
        # Check for duplicate album name under correct artist
        cur.execute("""
            SELECT id FROM albums
            WHERE name = ? AND artist_id = ?
        """, (album_name, correct_id))
        existing = cur.fetchone()

        if existing:
            existing_album_id = existing[0]

            # Redirect tracks to the correct album
            cur.execute("""
                UPDATE tracks
                SET album_id = ?
                WHERE album_id = ?
            """, (existing_album_id, album_id))

            # Delete duplicate old album
            cur.execute("DELETE FROM albums WHERE id = ?", (album_id,))
        else:
            # No duplicate → change album's artist to correct artist
            cur.execute("""
                UPDATE albums
                SET artist_id = ?
                WHERE id = ?
            """, (correct_id, album_id))

    # Delete the old artist entry
    cur.execute("DELETE FROM artists WHERE id = ?", (old_id,))

    conn.commit()
    conn.close()




def get_top_songs(db) -> dict:
    conn = sqlite3.connect(db)
    cur = conn.cursor()

    # Join listening_history → tracks → albums → artists
    cur.execute("""
        SELECT t.name, a.name, COUNT(l.id) AS plays
        FROM listening_history l
        JOIN tracks t ON l.track_id = t.id
        JOIN albums al ON t.album_id = al.id
        JOIN artists a ON al.artist_id = a.id
        GROUP BY t.name, a.name
        ORDER BY plays DESC
        LIMIT 5
    """)

    rows = cur.fetchall()
    conn.close()

    # Build dictionary: title only (no artist in output)
    top_songs = {row[0]: row[2] for row in rows}

    # Create bar plot
    song_names = list(top_songs.keys())
    play_counts = list(top_songs.values())

    plt.figure(figsize=(10, 6))
    plt.barh(song_names, play_counts)
    plt.title("Top 5 Most-Played Songs")
    plt.xlabel("Play Count")
    plt.ylabel("Song Name")
    plt.gca().invert_yaxis()  # Highest at top
    plt.tight_layout()
    plt.savefig("top_songs.png")
    plt.close()

    return top_songs




def get_top_artists(db):
    conn = sqlite3.connect(db)
    cur = conn.cursor()

    cur.execute("""
        SELECT a.name, COUNT(l.id) AS plays
        FROM listening_history l
        JOIN tracks t ON l.track_id = t.id
        JOIN albums al ON t.album_id = al.id
        JOIN artists a ON al.artist_id = a.id
        GROUP BY a.id
        ORDER BY plays DESC
        LIMIT 5
    """)

    rows = cur.fetchall()
    conn.close()

    return {artist: plays for artist, plays in rows}





def get_listen_length(db, song_dict) -> dict:
    conn = sqlite3.connect(db)
    cur = conn.cursor()

    listen_lengths = {}

    # song_dict is the dict returned by get_top_artists
    for artist in song_dict.keys():
        cur.execute("""
            SELECT SUM(t.song_length)
            FROM listening_history l
            JOIN tracks t ON l.track_id = t.id
            JOIN albums al ON t.album_id = al.id
            JOIN artists a ON al.artist_id = a.id
            WHERE a.name = ?
        """, (artist,))
        
        result = cur.fetchone()[0]
        total_minutes = round(result if result else 0, 2)
        listen_lengths[artist] = total_minutes

    conn.close()

    # Sort by total minutes listened, descending
    sorted_list = sorted(listen_lengths.items(), key=lambda x: x[1], reverse=True)

    # Write to discovery.txt in the required format
    with open("discovery.txt", "w") as f:
        f.write("Yearly Recap\n")
        for i, (artist, minutes) in enumerate(sorted_list, start=1):
            f.write(f"{i}) {artist} - {minutes} minutes\n")

class TestSpotifyWrapped(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Path to the original and fixed databases
        cls.original_db = "2025_listening_data.db"
        cls.fixed_db = "fixed_listening_data.db"

        if os.path.exists(cls.fixed_db):
            os.remove(cls.fixed_db)

        if os.path.exists('top_songs.png'):
            os.remove('top_songs.png')
        
        # Create a fixed version of the database for other tests
        shutil.copy2(cls.original_db, cls.fixed_db)
        clean_tracks(cls.fixed_db)
        # Fix the Charli XCX name in this copy
        fix_charli_xcx_name(cls.fixed_db)

    def setUp(self):
        # Create fresh connections for each test
        self.original_conn = sqlite3.connect(self.original_db)
        self.fixed_conn = sqlite3.connect(self.fixed_db)
        self.original_cursor = self.original_conn.cursor()
        self.fixed_cursor = self.fixed_conn.cursor()

    def tearDown(self):
        # Close connections after each test
        self.original_conn.close()
        self.fixed_conn.close()


    def test_clean_tracks(self):
        #check initial state in original database
        self.fixed_cursor.execute("SELECT COUNT(*) FROM tracks WHERE song_length > 10")
        initial_count = self.fixed_cursor.fetchone()[0]
        self.assertEqual(initial_count, 0, "Should have no tracks with length > 10 after cleanup")
        
        self.original_cursor.execute("SELECT COUNT(*) FROM tracks WHERE album_id IS NULL")
        initial_null_count = self.original_cursor.fetchone()[0]
        self.original_cursor.execute("SELECT COUNT(*) FROM tracks")
        total_tracks = self.original_cursor.fetchone()[0]
        
        self.fixed_cursor.execute("SELECT COUNT(*) FROM tracks WHERE album_id IS NULL")
        final_null_count = self.fixed_cursor.fetchone()[0]
        self.fixed_cursor.execute("SELECT COUNT(*) FROM tracks")
        final_total_tracks = self.fixed_cursor.fetchone()[0]
        
        self.assertEqual(final_null_count, 0, "Should have no tracks with NULL album_id after cleanup")
        self.assertEqual(total_tracks-final_total_tracks, initial_null_count, "There should not be any other deletions besides NULL album_id tracks")


    def test_fix_charli_xcx_name(self):
        # Check initial state in original database
        self.original_cursor.execute("SELECT COUNT(*) FROM artists WHERE name LIKE 'Charli%xcx'")
        lower_initial = self.original_cursor.fetchone()[0]
        self.original_cursor.execute("SELECT COUNT(*) FROM artists WHERE name LIKE 'Charli%XCX'")
        upper_initial = self.original_cursor.fetchone()[0]
        initial_count = lower_initial + upper_initial
        self.assertGreater(initial_count, 1, "Should have multiple Charli XCX entries initially")
        
        # Check final state in fixed database
        self.fixed_cursor.execute("SELECT COUNT(*), name FROM artists WHERE name LIKE 'Charli%xcx' OR name LIKE 'Charli%XCX'")
        final_count, name = self.fixed_cursor.fetchone()
        self.assertEqual(final_count, 1, "Should have only one Charli xcx entry after fix")
        self.assertEqual(name, 'Charli xcx')


    def test_get_top_songs(self):
        top_songs = get_top_songs(self.fixed_db)
        
        # Check if returns exactly 5 songs
        self.assertEqual(len(top_songs), 5)
        
        # Verify expected top songs
        expected_songs = {
            'Abracadabra': 56,
            'Miss Possessive': 38,
            'eat, sleep, slay, 🔁': 41,
            'materiaL hor$e': 40,
            'Revolving Door': 39
        }
        
        self.assertEqual(top_songs, expected_songs)
        
        # Check if visualization file was created
        self.assertTrue(os.path.exists('top_songs.png'))
        
        # Check if the values are in descending order
        plays = list(top_songs.values())
        self.assertEqual(plays, sorted(plays, reverse=True))

    def test_get_top_artists(self):
        top_artists = get_top_artists(self.fixed_db)
        
        # Verify expected top artists
        expected_artists = {
            'Bad Bunny': 196,
            'Lady Gaga': 222,
            'Tate McRae': 188,
            'FKA twigs': 160,
            'horsegiirL': 149
        }
        
        self.assertEqual(top_artists, expected_artists)
        
        # Check if values are in descending order
        plays = list(top_artists.values())
        self.assertEqual(plays, sorted(plays, reverse=True))
    
    def test_get_listen_length(self):
        top_artists = get_top_artists(self.fixed_db)
        get_listen_length(self.fixed_db, top_artists)
        
        # Check if discovery.txt was created
        self.assertTrue(os.path.exists('discovery.txt'))
        
        # Verify contents of discovery.txt
        with open('discovery.txt', 'r') as f:
            content = f.readlines()
        
        check = lambda x: re.search(r'\d\)\s+([\w\s]+)\-\s+([\d\.]+)', x).group(1, 2)
        correct = lambda x: (x[0].strip(), x[1])
        
        self.assertEqual(len(content), 6)  # 1 header + 5 artists
        self.assertEqual(content[0].strip(), "Yearly Recap")
        self.assertEqual(correct(check(content[1])), ("Lady Gaga", "760.49"))
        self.assertEqual(correct(check(content[2])), ("Bad Bunny", "718.99"))
        self.assertEqual(correct(check(content[3])), ("horsegiirL", "647.02"))
        self.assertEqual(correct(check(content[4])), ("Tate McRae", "604.53"))
        self.assertEqual(correct(check(content[5])), ("FKA twigs", "488.7"))


if __name__ == '__main__':
    unittest.main(verbosity=2)
