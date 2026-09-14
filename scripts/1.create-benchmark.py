import argparse
import json
import os
import random
import re

# Constants and variables
DATA_FOLDERNAME = "data"
RAW_DATA_FOLDERNAME = "raw"
PROVERBS_DATA_FILENAME = "dipromit.tsv"
SCENARIOS_DATA_FILENAME = "scenarios.tsv"
UNKNOWN_LABEL = "Unknown"
CLOSENESS_MAPPING = {
    "Abruzzo": ["Marche", "Molise", "Lazio"],
    "Basilicata": ["Puglia", "Calabria", "Campania"],
    "Calabria": ["Basilicata", "Puglia", "Sicilia"], 
    "Campania": ["Lazio", "Molise", "Puglia", "Basilicata"], 
    "Emilia-Romagna": ["Lombardia", "Veneto", "Marche", "Toscana", "Liguria", "Piemonte"], 
    "Friuli-Venezia Giulia": ["Veneto"],
    "Lazio": ["Toscana", "Umbria", "Marche", "Abruzzo", "Molise", "Campania"], 
    "Liguria": ["Piemonte", "Emilia-Romagna", "Toscana"], 
    "Lombardia": ["Trentino-Alto Adige", "Veneto", "Emilia-Romagna", "Piemonte"], 
    "Marche": ["Emilia-Romagna", "Abruzzo", "Lazio", "Umbria", "Toscana"], 
    "Molise": ["Abruzzo", "Puglia", "Campania", "Lazio"], 
    "Piemonte": ["Valle d'Aosta", "Lombardia", "Emilia-Romagna", "Liguria"], 
    "Puglia": ["Molise", "Basilicata", "Campania", "Calabria", "Sicilia"], 
    "Sardegna": [],
    "Sicilia": ["Calabria", "Puglia"], 
    "Toscana": ["Emilia-Romagna", "Marche", "Umbria", "Lazio"], 
    "Trentino-Alto Adige": ["Veneto", "Lombardia"], 
    "Umbria": ["Marche", "Lazio", "Toscana"], 
    "Valle d'Aosta": ["Piemonte"], 
    "Veneto": ["Trentino-Alto Adige", "Friuli-Venezia Giulia", "Emilia-Romagna", "Lombardia"]
}

# Fix a seed for reproducibility
random.seed(0)


def get_proverbs_data(proverbs_filepath):
    """"""
    proverbs_by_id = dict()
    proverbs_by_area = {
        "Abruzzo": {}, "Basilicata": {}, "Calabria": {}, "Campania": {}, "Emilia-Romagna": {}, "Friuli-Venezia Giulia": {},
        "Lazio": {}, "Liguria": {}, "Lombardia": {}, "Marche": {}, "Molise": {}, "Piemonte": {}, "Puglia": {}, "Sardegna": {},
        "Sicilia": {}, "Toscana": {}, "Trentino-Alto Adige": {}, "Umbria": {}, "Valle d'Aosta": {}, "Veneto": {}}
    proverb_ids_with_alternatives = []
    proverb_ids_with_variants = []

    # Open the file with proverbs and store relevant information by region
    with open(proverbs_filepath, "r") as f:
        next(f)
        for line in f:
            line_parts = line.rstrip("").split("\t")
            proverb_id = line_parts[0]
            proverb_text = line_parts[1]
            proverb_translation = line_parts[2]
            proverb_meaning = line_parts[3]
            proverb_region = line_parts[4]
            proverb_province = line_parts[5] if line_parts[5] != "" else UNKNOWN_LABEL
            proverb_municipality = line_parts[6] if line_parts[6] != "" else UNKNOWN_LABEL
            proverb_alternatives = line_parts[7].split("; ")
            proverb_variants = line_parts[8].split("; ")

            if proverb_province not in proverbs_by_area[proverb_region]:
                proverbs_by_area[proverb_region][proverb_province] = {}
            if proverb_municipality not in proverbs_by_area[proverb_region][proverb_province]:
                proverbs_by_area[proverb_region][proverb_province][proverb_municipality] = []

            proverbs_by_id[proverb_id] = {"text": proverb_text, "translation": proverb_translation, "meaning": proverb_meaning}
            proverbs_by_area[proverb_region][proverb_province][proverb_municipality].append(proverb_id)

            if any(proverb_alternatives):
                proverb_ids_with_alternatives.append(proverb_id)
            if any(proverb_variants):
                proverb_ids_with_variants.append(proverb_id)

    proverb_ids_to_exclude = list(set(proverb_ids_with_alternatives) | set(proverb_ids_with_variants))

    return proverbs_by_id, proverbs_by_area, proverb_ids_to_exclude


def get_scenarios_data(scenarios_filepath, proverbs_by_id):
    """"""

    def compose_scenario(proverb_context, proverb_action, proverb_result, proverb_hint, actor_1, actor_2):
        """"""
        scenario_text = " ".join([proverb_context, proverb_action, proverb_result, proverb_hint])
        
        return scenario_text

    scenarios_with_answer = dict()

    with open(scenarios_filepath, "r") as f:
        next(f)
        for idx, line in enumerate(f):
            line_parts = line.rstrip("").split("\t")
            proverb_id = line_parts[0]
            proverb_region = line_parts[4]
            proverb_province = line_parts[5]
            proverb_municipality = line_parts[6]
            proverb_context = line_parts[7]
            proverb_action = line_parts[8]
            proverb_result = line_parts[9]
            proverb_hint = line_parts[10]

            scenarios_with_answer[str(idx+1)] = {
                "id": str(idx+1),
                "scenario_text": compose_scenario(proverb_context, proverb_action, proverb_result, proverb_hint, "actor_1", "actor_2"),
                "scenario_translation": proverbs_by_id[proverb_id]["translation"],
                "proverb_id": proverb_id,
                "proverb_region": proverb_region,
                "proverb_province": proverb_province,
                "proverb_municipality": proverb_municipality,
                "proverb_text": proverbs_by_id[proverb_id]["text"]
            }

    return scenarios_with_answer


def create_benchmark_data(output_filepath, benchmark_variant, scenarios_with_answers, proverbs_by_id, proverbs_by_area, proverb_ids_to_exclude):
    """"""

    def flatten_ids(data):
        """"""
        ids = []
            
        if isinstance(data, dict):
            for value in data.values():
                ids.extend(flatten_ids(value))
        elif isinstance(data, list):
            for item in data:
                ids.extend(flatten_ids(item))
        else:
            ids.append(data)
            
        return ids

    def postprocess_scenario_text(scenario_text, benchmark_variant):
        """"""
        scenario_text = scenario_text.replace("[", "").replace("]", "") # remove parentheses denoting actors
        
        if benchmark_variant == "without-geo":
            scenario_text = re.sub(r" \{.*?\}", "", scenario_text) # remove parentheses and their content denoting places and the space before them
        else:
            scenario_text = scenario_text.replace("{", "").replace("}", "") # remove parentheses denoting places and the space before them
        
        return scenario_text

    def get_proverbs_from_same_area(_id, region, province, municipality, proverbs_by_id, ids_to_exclude):
        """"""
        available_ids = flatten_ids(proverbs_by_area[region])
        candidate_ids = [item for item in available_ids if item not in ids_to_exclude]
        candidate_ids = [item for item in candidate_ids if item != _id]
        chosen_ids = random.sample(candidate_ids, 1)

        return proverbs_by_id[chosen_ids[0]]["text"], proverbs_by_id[chosen_ids[0]]["translation"]

    def get_proverbs_from_close_area(_id, region, province, municipality, proverbs_by_id, ids_to_exclude):
        """"""
        if region == "Sardegna":
            regions_to_include = CLOSENESS_MAPPING[region] + [region]
        else:
            regions_to_include = CLOSENESS_MAPPING[region]

        filtered_proverbs_by_area = {k: v for k, v in proverbs_by_area.items() if k in regions_to_include}
        available_ids = flatten_ids(filtered_proverbs_by_area)
        candidate_ids = [item for item in available_ids if item not in ids_to_exclude]
        candidate_ids = [item for item in candidate_ids if item != _id]
        chosen_ids = random.sample(candidate_ids, 1)

        return proverbs_by_id[chosen_ids[0]]["text"], proverbs_by_id[chosen_ids[0]]["translation"]

    def get_proverbs_from_distant_area(_id, region, province, municipality, proverbs_by_id, ids_to_exclude):
        """"""
        regions_to_exclude = CLOSENESS_MAPPING[region] + [region]

        filtered_proverbs_by_area = proverbs_by_area.copy()
        for region in regions_to_exclude:
            filtered_proverbs_by_area.pop(region, None)
        available_ids = flatten_ids(filtered_proverbs_by_area)
        candidate_ids = [item for item in available_ids if item not in ids_to_exclude]
        candidate_ids = [item for item in candidate_ids if item != _id]
        chosen_ids = random.sample(candidate_ids, 1)

        return proverbs_by_id[chosen_ids[0]]["text"], proverbs_by_id[chosen_ids[0]]["translation"]

    benchmark_data = dict()

    for scenario_id, scenario_values in scenarios_with_answers.items():
        unique_id = scenario_id + "_" + scenario_values["proverb_id"]
        benchmark_data[unique_id] = {
            "id": unique_id,
            "scenario_id": scenario_id,
            "proverb_id": scenario_values["proverb_id"],
            "scenario_question": postprocess_scenario_text(scenario_values["scenario_text"], benchmark_variant),
            "proverb_choices": [],
            "proverb_region": scenario_values["proverb_region"],
            "proverb_province": scenario_values["proverb_province"],
            "proverb_municipality": scenario_values["proverb_municipality"],
        }

        choices = []

        choice_1 = {
            "id": "",
            "text": scenario_values["proverb_text"],
            "translation": scenario_values["scenario_translation"],
            "label": "Correct"
        }
        choices.append(choice_1)

        text_same, transl_same = get_proverbs_from_same_area(
                scenario_values["proverb_id"], scenario_values["proverb_region"], scenario_values["proverb_province"], 
                scenario_values["proverb_municipality"], proverbs_by_id, proverb_ids_to_exclude)
        choice_2 = {
            "id": "",
            "text": text_same,
            "translation": transl_same,
            "label": "Wrong (same geographical area)"
        }
        choices.append(choice_2)

        text_close, transl_close = get_proverbs_from_close_area(
                scenario_values["proverb_id"], scenario_values["proverb_region"], scenario_values["proverb_province"], 
                scenario_values["proverb_municipality"], proverbs_by_id, proverb_ids_to_exclude)
        choice_3 = {
            "id": "",
            "text": text_close,
            "translation": transl_close,
            "label": "Wrong (close geographical area)"
        }
        choices.append(choice_3)

        text_distant, transl_distant = get_proverbs_from_distant_area(
                scenario_values["proverb_id"], scenario_values["proverb_region"], scenario_values["proverb_province"], 
                scenario_values["proverb_municipality"], proverbs_by_id, proverb_ids_to_exclude)
        choice_4 = {
            "id": "",
            "text": text_distant,
            "translation": transl_distant,
            "label": "Wrong (distant geographical area)"
        }
        choices.append(choice_4)

        random.shuffle(choices)

        for choice, _id in zip(choices, ["A", "B", "C", "D"]):
            choice["id"] = _id

        benchmark_data[unique_id]["proverb_choices"] = choices

        benchmark_data[unique_id]["answer_gold"] = next(
            answer["id"] for answer in benchmark_data[unique_id]["proverb_choices"] if answer["label"] == "Correct")

    with open(output_filepath, "w") as f:
        json.dump(benchmark_data, f, indent=4, ensure_ascii=False)


def main():
    """"""
    # Define the command line arguments
    parser = argparse.ArgumentParser()
    parser.add_argument("--proverbs_filepath", type=str, 
        default=os.path.join(DATA_FOLDERNAME, RAW_DATA_FOLDERNAME, PROVERBS_DATA_FILENAME),
        help="The path to the dataset of proverbs.")
    parser.add_argument("--scenarios_filepath", type=str, 
        default=os.path.join(DATA_FOLDERNAME, RAW_DATA_FOLDERNAME, SCENARIOS_DATA_FILENAME),
        help="The path to the dataset of scenarios for selected proverbs.")
    parser.add_argument("--benchmark_variant", type=str, 
        default="with-geo", choices=["with-geo", "without-geo"],
        help="The variant of the benchmark to create (choices: with-geo, without-geo).")
    parser.add_argument("--output_folder", type=str, 
        default=DATA_FOLDERNAME,
        help="The folder where to write the multiple-choice benchmark dataset.")
    args = parser.parse_args()

    output_filepath = os.path.join(args.output_folder, "benchmark-" + args.benchmark_variant + ".json")

    # Read and store information from the dataset of proverbs
    proverbs_by_id, proverbs_by_area, proverb_ids_to_exclude = get_proverbs_data(args.proverbs_filepath)

    # Read and store information from the dataset of scenarios
    scenarios_with_answers = get_scenarios_data(args.scenarios_filepath, proverbs_by_id)
    print(scenarios_with_answers)

    # Create and format the multiple-choice benchmark dataset and write it to the output file
    create_benchmark_data(output_filepath, args.benchmark_variant, scenarios_with_answers, proverbs_by_id, proverbs_by_area, proverb_ids_to_exclude)


if __name__ == "__main__":
    main()
