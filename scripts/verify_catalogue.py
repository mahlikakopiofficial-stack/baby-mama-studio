from app.catalog import load_episodes, load_characters

episodes = load_episodes()
character_ids = {item["id"] for item in load_characters()["characters"]}
assert len(episodes) == 100
assert len({item["episode_id"] for item in episodes}) == 100
assert {item["season"] for item in episodes} == set(range(1, 11))
for item in episodes:
    assert set(item["characters"]).issubset(character_ids)
    assert item["title"] and item["summary"] and item["short_hook"] and item["learning_moment"]
print("Verified 100 unique episodes across 10 seasons.")
