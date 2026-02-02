

from propositional_logic.random_gen.gen_dataset import *
from propositional_logic.random_gen.theorem_encoding import *
from propositional_logic.random_gen.data import *
from tqdm import tqdm
import os
import concurrent.futures
from propositional_logic.random_gen.package_data import *
from propositional_logic.random_gen.params import *


def process_encoding(encoding:int):
    create_datapoint(encoding, NUM_VARS)

def judge_encoding(encoding:int) -> bool:
    return check_prop_worth_pursuing(encoding, NUM_VARS, MIN_TAE, MAX_TAE)
            # while ((not check_prop_worth_pursuing(encoding, 5, 5)) 
            #         or encoding in unique_encodings):
            #     encoding = random.randint(0, 10 ** 30)

def parallel_gen():
    os.makedirs("data_5_vars", exist_ok=True)
    limit = TOTAL_THEOREMS_TO_GENERATE

    if not os.path.exists("data_5_vars/_all_theorems.json"):
        with open("data_5_vars/_all_theorems.json", "w") as f:
            json.dump([], f)  

    with open("data_5_vars/_all_theorems.json", "r") as f:
        unique_encodings = set(json.load(f))

    with concurrent.futures.ProcessPoolExecutor(max_workers=NUM_WORKERS) as executor:
        # checked = executor.map(judge_encoding, tqdm(unique_encodings))
        checked = list(tqdm(executor.map(judge_encoding, unique_encodings, chunksize=CHUNK_SIZE), total=len(unique_encodings)))
    if not all(checked):
        raise ValueError("Some encodings are not worth pursuing, please delete _all_theorems.json and try again", 
                         "success", len([c for c in checked if c]), "total" , len(checked))

    initial_encoding_size = len(unique_encodings)
    num_successes = 0
    num_total = 0
    while len(unique_encodings) < limit:
        print(f"unique_encodings: {len(unique_encodings)} / {limit}, num_successes: {num_successes}, num_total: {num_total}")
        def add_new_encodings(size):
            nonlocal num_successes, num_total
            encodings_to_check = [random.randint(MIN_THEOREM_NUMBER, MAX_THEOREM_NUMBER) 
                                    for i in tqdm(range(size))]
            with concurrent.futures.ProcessPoolExecutor(max_workers=NUM_WORKERS) as executor:
                # checked = executor.map(judge_encoding, tqdm(unique_encodings))
                checked = list(tqdm(executor.map(judge_encoding, encodings_to_check, chunksize=CHUNK_SIZE), total=len(encodings_to_check)))

            
            new_encodings = {encoding for encoding, valid in zip(encodings_to_check, checked) if valid}
            unique_encodings.update(new_encodings)

            num_successes += len(new_encodings)
            num_total += size

            with open("data_5_vars/_all_theorems.json", "w") as f:
                json.dump(list(unique_encodings), f)  

        if num_total == 0:
            next_checking_size = (limit - len(unique_encodings))* PARALLEL_SUCCESS_RATE_MULTIPLIER
        elif num_successes == 0:
            next_checking_size = next_checking_size * PARALLEL_SUCCESS_RATE_MULTIPLIER # this is exponential
        else:
            # do not grow this number too much
            proposed_checking_size = int (((num_total / num_successes) * (limit - len(unique_encodings))))
            if proposed_checking_size > next_checking_size * PARALLEL_SUCCESS_RATE_MULTIPLIER:
                next_checking_size = next_checking_size * PARALLEL_SUCCESS_RATE_MULTIPLIER
            else:
                next_checking_size = proposed_checking_size
            if next_checking_size > 10 ** 6:
                next_checking_size = 10 ** 6
        add_new_encodings(next_checking_size)

    unique_encodings = list(unique_encodings)[:limit]

    with open("data_5_vars/_all_theorems.json", "w") as f:
        json.dump(unique_encodings, f)  

                
    with concurrent.futures.ProcessPoolExecutor(max_workers=NUM_WORKERS) as executor:
        # futures = [executor.submit(process_encoding, encoding) for encoding in unique_encodings]
        # for _ in tqdm(concurrent.futures.as_completed(futures), total=len(unique_encodings)):
        #     pass

        list(tqdm(executor.map(process_encoding, unique_encodings, chunksize=CHUNK_SIZE), total=len(unique_encodings)))

    package_encoding(NUM_VARS)
    

def non_parallel_gen():
    os.makedirs("data_5_vars", exist_ok=True)
    limit = TOTAL_THEOREMS_TO_GENERATE

    if not os.path.exists("data_5_vars/_all_theorems.json"):
        unique_encodings : Set[int] = set()
        while len(unique_encodings) < limit:
            for i in tqdm(range((limit - len(unique_encodings)) * NON_PARALLEL_SUCCESS_RATE_MULTIPLIER)):
                candidate = random.randint(MIN_THEOREM_NUMBER, MAX_THEOREM_NUMBER) 
                if judge_encoding(candidate):
                    unique_encodings.add(candidate)
            # tqdm.update()

        unique_encodings = list(unique_encodings)[:limit]

        with open("data_5_vars/_all_theorems.json", "w") as f:
            json.dump(unique_encodings, f)  

    with open("data_5_vars/_all_theorems.json", "r") as f:
        unique_encodings = json.load(f)
                
    # with concurrent.futures.ProcessPoolExecutor(max_workers=NUM_WORKERS) as executor:
        # futures = [executor.submit(process_encoding, encoding) for encoding in unique_encodings]
        # for _ in tqdm(concurrent.futures.as_completed(futures), total=len(unique_encodings)):
        #     pass

        # list(tqdm(executor.map(process_encoding, unique_encodings, chunksize=CHUNK_SIZE), total=len(unique_encodings)))
    for encoding in tqdm(unique_encodings):
        create_datapoint(encoding, NUM_VARS)

    package_encoding(NUM_VARS)
    



if __name__ == "__main__":
    parallel_gen()
    # non_parallel_gen()