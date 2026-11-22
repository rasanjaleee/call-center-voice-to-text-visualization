# -*- coding: utf-8 -*-

from pathlib import Path

from classifier import (
    compute_graph_frequencies
)

from visualization import (
    build_tree_structure,
    save_tree_to_json
)

def load_transcripts():

    folder = Path("transcripts")

    transcripts = []

    for file in sorted(folder.glob("*.txt")):

        txt = file.read_text(
            encoding="utf-8"
        ).strip()

        if txt:
            transcripts.append(txt)

    return transcripts

def main():

    transcripts = load_transcripts()

    counts = compute_graph_frequencies(transcripts)

    tree = build_tree_structure(
        counts,
        len(transcripts)
    )

    save_tree_to_json(
        tree,
        "tree_structure.json"
    )

    print("Completed.")

if __name__ == "__main__":
    main()