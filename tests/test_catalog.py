from app.catalog import load_episodes, load_characters


def test_catalogue_has_100_episodes_and_10_seasons():
    episodes = load_episodes()
    assert len(episodes) == 100
    assert len({episode["episode_id"] for episode in episodes}) == 100
    assert {episode["season"] for episode in episodes} == set(range(1, 11))


def test_episode_character_references_exist():
    character_ids = {item["id"] for item in load_characters()["characters"]}
    for episode in load_episodes():
        assert set(episode["characters"]).issubset(character_ids)
        assert episode["title"]
        assert episode["learning_moment"]
