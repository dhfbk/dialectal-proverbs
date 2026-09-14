import argparse
import json
import logging
import os
import sys
import tqdm
from huggingface_hub import login
from random import seed
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig, GenerationConfig, set_seed


# Constants and variables
HF_TOKEN = ""       # Set your own Hugging Face token here
SCENARIO_PLACEHOLDER = "$SCENARIO$"
CHOICES_PLACEHOLDER = "$OPTIONS$"

# Login to HuggingFace (for using restricted models) using a personal token
login(HF_TOKEN)

# Initialize the logger
logger = logging.getLogger(__name__)


def get_output(full_model_name, scenario, choices, prefix, model, tokenizer, additional_params):
    """"""
    # Replace the $SCENARIO$ placeholder with the actual scenario from benchmark data
    prefix = prefix.replace(SCENARIO_PLACEHOLDER, scenario)

    # Replace the $CHOICES$ placeholder with the actual choices from benchmark data
    choices_string = ""
    for choice in choices:
        choices_string += choice["id"] + ") " + choice["text"] + "\n"
    instruction = prefix.replace(CHOICES_PLACEHOLDER, choices_string)

    # Give the input instruction to the tokenizer
    inputs = tokenizer(instruction, return_tensors="pt")
    inputs = inputs.to('cuda')

    # Set the additional parameters to the generation function, and get the generated outputs
    if additional_params:
        outs = model.generate(**inputs, **additional_params) 
    else:
        outs = model.generate(**inputs)

    # Decode the outputs
    output = tokenizer.batch_decode(outs, skip_special_tokens=True)[0]

    # Log the results (instruction and output together)
    logger.info(" Instruction and output together:\n\n\"" + output + "\"\n")

    return output[len(instruction):]


def main():
    """"""
    # Define the command line arguments
    parser = argparse.ArgumentParser()
    parser.add_argument("--prompt", type=str, default="type-1",
        choices=["type-1", "type-2", "type-3"], 
        help="The prompt type to be used.")
    parser.add_argument("--model", type=str, default="llama-3.1-8B",
        choices=["llama-3.1-8B", "gemma-2-9B", "qwen-2.5-7B", "mistral-0.3-7B", "mixtral-0.1-8x7B", "llamantino-3-anita-8B", "minerva-1.0-7B"],
        help="The model (short name) to be used for prediction.")
    parser.add_argument("--input_filepath", type=str, default="data/benchmark-with-geo.json",
        help="The filepath of the multiple-choice benchmark dataset.")
    parser.add_argument("--output_folder", type=str, default="results",
        help="The output folder where to write the output files with results.")
    parser.add_argument("--seed", type=str, default="0",
        help="The seed to use to ensure reproducibility.")
    args = parser.parse_args()

    # Define the logger
    log_filename = args.input_filepath[15:-5] + "_" + args.model + "_" + args.seed + "_" + args.prompt + ".log"
    log_filepath = os.path.join(args.output_folder, log_filename)
    logging.basicConfig(filename=log_filepath, level=logging.INFO)

    # Set the seeds to ensure reproducibility
    set_seed(int(args.seed))
    seed(int(args.seed))

    # Get the full model name as in Hugging Face from the given "model" command line argument
    if args.model == "llama-3.1-8B":
        full_model_name = "meta-llama/Llama-3.1-8B-Instruct"
    elif args.model == "gemma-2-9B":
        full_model_name = "google/gemma-2-9b-it"
    elif args.model == "qwen-2.5-7B":
        full_model_name = "Qwen/Qwen2.5-7B-Instruct"
    elif args.model == "mistral-0.3-7B":
        full_model_name = "mistralai/Mistral-7B-Instruct-v0.3"
    elif args.model == "mixtral-0.1-8x7B":
        full_model_name = "mistralai/Mixtral-8x7B-Instruct-v0.1"
    elif args.model == "llamantino-3-anita-8B":
        full_model_name = "swap-uniba/LLaMAntino-3-ANITA-8B-Inst-DPO-ITA"
    elif args.model == "minerva-1.0-7B":
        full_model_name = "sapienzanlp/Minerva-7B-instruct-v1.0"
    else:
        sys.exit(f"The model \"{model}\" is not supported. Exit.")

    # Get the prompt
    if args.prompt == "type-1":
        prefix = "Dato il seguente contesto comunicativo, scegli il proverbio dialettale più appropriato tra le opzioni proposte.\n\n" + SCENARIO_PLACEHOLDER + "\n" + CHOICES_PLACEHOLDER + "\nNon includere commenti o caratteri speciali alla risposta. Le risposte possibili sono solo A, B, C, D.\n\nRisposta: "
    elif args.prompt == "type-2":
        prefix = "Scegli il proverbio più appropriato.\n\n" + SCENARIO_PLACEHOLDER + "\n" + CHOICES_PLACEHOLDER + "\nNon includere commenti o caratteri speciali alla risposta. Le risposte possibili sono solo A, B, C, D.\n\nRisposta: "
    elif args.prompt == "type-3":
        prefix = "Scegli il proverbio dialettale più appropriato tra le opzioni proposte data la seguente scena comunicativa.\n\n" + SCENARIO_PLACEHOLDER + "\n" + CHOICES_PLACEHOLDER + "\nNon includere commenti o caratteri speciali alla risposta. Le risposte possibili sono solo A, B, C, D.\n\nRisposta: "
    else:
        sys.exit("The prompt type \"{prompt}\" is not supported. Exit.")

    # Get the input data (i.e., the benchmark data file)
    with open(args.input_filepath) as f:
        data = json.load(f)

    # Initialize the dictionary that will hold the results
    results = {}

    # Download the configuration from Hugging Face and cache it
    generation_config = GenerationConfig.from_pretrained(full_model_name)
    
    # Set quantization if needed
    if args.model == "mixtral-0.1-8x7B": # Mixtral can successfully load in 4bit only
        quantization_config = BitsAndBytesConfig(load_in_4bit=True)
    else:
        quantization_config = BitsAndBytesConfig(load_in_8bit=True)

    # Define additional parameters to be set for all models on the specific task
    # "max_new_tokens=1" since we expect just a letter as output, whereas "do_sample=True" to enable multinomial sampling
    if (args.model == "gemma-2-9B") or (args.model == "minerva-1.0-7B"): # Gemma and Minerva typically add an extra "\n" character at the beginning of the output
        additional_params = {"max_new_tokens": 2, "do_sample": True}
    else:
        additional_params = {"max_new_tokens": 1, "do_sample": True}
    # additional_params = {"max_new_tokens": 1, "do_sample": True}

    # Download the model and configuration from Hugging Face and cache it
    # Also set quantization (e.g., in 4bit if needed) and delegate automatic loading on GPU
    model = AutoModelForCausalLM.from_pretrained(
        full_model_name, quantization_config=quantization_config, device_map="auto")
    
    # Instantiate the tokenizer of the model
    tokenizer = AutoTokenizer.from_pretrained(full_model_name)

    # Log basic information about the current run
    logger.info("============================================================\n")
    logger.info(" Model:\n" + args.model + " (" + full_model_name + ")\n")
    logger.info(" Seed:\n" + args.seed + "\n")
    logger.info(" Input filepath:\n" + args.input_filepath + "\n")
    logger.info(" Output folder:\n" + args.output_folder + "\n")
    logger.info(" Prompt:\n\n" + str(prefix) + "\n")
    logger.info(" Generation config:\n" + str(generation_config) + "\n")
    logger.info(" Additional params:\n" + str(additional_params) + "\n")
    logger.info("============================================================\n")

    # Iterate through the data instances in the benchmark data file
    for key, line in tqdm.tqdm(data.items()):
        # Get the scenario text and proverb choices
        scenario = line["scenario_question"]
        choices = line["proverb_choices"]
        
        # Get the output by the model
        output = get_output(full_model_name, scenario, choices, prefix, model, tokenizer, additional_params)

        # Log the output
        logger.info(" Output for \"" + line["id"] + "\":\n\n\"" + output + "\"\n")

        # Store prediction, then save the full data along with the prediction to the results dictionary
        line["answer_pred"] = output.strip() # postprocess by removing leading and ending spaces that may occasionally occur
        results[line["id"]] = line

    # Create the output folder if it does not exist yet
    if not os.path.exists(args.output_folder):
        os.makedirs(args.output_folder)

    # Write the results for the current run to the output folder
    pred_filename = args.input_filepath[15:-5] + "_" + args.model + "_" + args.seed + "_" + args.prompt + ".json"
    pred_filepath = os.path.join(args.output_folder, pred_filename)
    with open(pred_filepath, "w") as f:
        json.dump(results, f, indent=4, ensure_ascii=False)

if __name__ == "__main__":
        main()