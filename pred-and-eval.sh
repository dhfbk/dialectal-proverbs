# Variables declaration
declare -a BENCHMARKS=("with-geo" "without-geo")
declare -a PROMPTS=("type-1" "type-2" "type-3")
declare -a MODELS=("llama-3.1-8B" "qwen-2.5-7B" "mistral-0.3-7B" "gemma-2-9B" "llamantino-3-anita-8B" "minerva-1.0-7B" "llama-3.1-70B" "qwen-2.5-72B" "mixtral-0.1-8x7B" "gemma-2-27B")
declare -a SEEDS=("0" "42" "101" "399" "565")
DATA_FOLDER="data"
OUTPUT_FOLDER="results"


for BENCHMARK in "${BENCHMARKS[@]}"
do
	for PROMPT in "${PROMPTS[@]}"
	do
		for MODEL in "${MODELS[@]}"
		do
			for SEED in "${SEEDS[@]}"
			do
				# Run prediction
				python scripts/2.predict.py \
					--prompt $PROMPT \
					--model $MODEL \
					--input_filepath ${DATA_FOLDER}/benchmark-${BENCHMARK}.json \
					--output_folder $OUTPUT_FOLDER \
					--seed $SEED

				# Run evaluation
				RESULTS_FILEPATH=${OUTPUT_FOLDER}/${BENCHMARK}_${MODEL}_${SEED}_${PROMPT}.json
				python scripts/3.evaluate.py \
					--results_filepath $RESULTS_FILEPATH \
					--output_filepath ${OUTPUT_FOLDER}/${BENCHMARK}_${MODEL}_${SEED}_${PROMPT}.scores.json
			done
		done
	done
done