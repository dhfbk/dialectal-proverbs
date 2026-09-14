import argparse
import os
import json
import sys


def main():
    """"""
    # Define the command line arguments
    parser = argparse.ArgumentParser()
    parser.add_argument("--results_filepath", type=str, default=os.path.join("results", "llama-3.1-8B_0_type-1.json"))
    parser.add_argument("--output_filepath", type=str, default=os.path.join("results", "llama-3.1-8B_0_type-1.scores.json"))
    args = parser.parse_args()

    # Load the results
    with open(args.results_filepath, "r") as f:
        data = json.load(f)

    scores = {}

    total = len(data)
    correct = 0
    wrong_same = 0
    wrong_close = 0
    wrong_distant = 0
    wrong_other = 0

    for instance in data.values():
        # If the prediction is in the foreseen label set, count the correct and wrong ones
        if instance["answer_pred"] in ["A", "B", "C", "D"]:
            # If the prediction is correct, increment the counter for correct
            if instance["answer_pred"] == instance["answer_gold"]:
                correct += 1
            # O.w., increment the counter for the relevant type of wrong option
            else:
                for proverb_choice in instance["proverb_choices"]:
                    if proverb_choice["id"] == instance["answer_pred"]:
                        if proverb_choice["label"] == "Wrong (same geographical area)":
                            wrong_same += 1
                        elif proverb_choice["label"] == "Wrong (close geographical area)":
                            wrong_close += 1
                        elif proverb_choice["label"] == "Wrong (distant geographical area)":
                            wrong_distant += 1
                        else:
                            sys.exit(f"ERROR. Unhandled case.")
        # If the prediction is not in the foreseen label set, count it as a wrong one due to instruction-following issues
        else:
            wrong_other += 1

    scores["accuracy"] = round(correct / total if total > 0 else 0, 4)
    scores["correct"] = correct
    scores["wrong_same_area"] = wrong_same
    scores["wrong_close_area"] = wrong_close
    scores["wrong_distant_area"] = wrong_distant
    scores["wrong_other"] = wrong_other

    # Save the output to a file
    with open(args.output_filepath, "w") as f:
        json.dump(scores, f, indent=4)

if __name__ == "__main__":
    main()