import math

def merge_sorted (a,b,key = lambda x:x):

    result = []  # Uses the two-pointer technique.
    i = 0
    j = 0

    while i < len(a) and j < len(b):
        if key(a[i]) <= key(b[j]):
            result.append(a[i])
            i = i+1
        else:
            result.append(b[j])  ## Merges two already-sorted lists into one sorted list.
            j = j+1
    result.extend(a[i:])  # If keys are equal, the item from list a comes first.

    result.extend(b[j:])
    return result


def second_highest_fare(fares):
    highest =None
    second_highest = None

    for fare in fares:

        if highest is None or fare > highest:
            second_highest = highest
            highest = fare
        elif fare != highest and (
            second_highest is None or fare > second_highest
        ):         # Returns None if fewer than two distinct fares exist.
            second_highest = fare

    return second_highest  # Return the second-highest fare


def duplicate_bookings(bookings):

    counts = {}
    duplicate = []  # Find duplicate passenger-trip booking pairs.

    for booking in bookings:
        key = (booking["passenger_id"] , booking["trip_id"])
        counts[key] = counts.get(key,0) + 1  # Uses one pass with a dictionary of counts.
    for key,value in counts.items():
        if value>1:
            duplicate.append(key)

    return sorted(duplicate)   # Returns sorted (passenger_id, trip_id) pairs.


def pairs_for_budget_nested(fares,budget):
    pairs = []  #  Find all index pairs whose fares add up to the budget
    comparisons = 0

    for i in range(0,len(fares)):
        for j in range(i+1,len(fares)):   # Uses two nested loops.
            comparisons += 1

            if fares[i] + fares[j] == budget:
                pairs.append((i,j))

    return pairs,comparisons   #  Returns (pairs, comparisons).


def pairs_for_budget_hashed(fares, budget):
    """
    Find all index pairs whose fares add up to the budget.
    Returns (pairs, lookups).
    Uses a dictionary to find matching earlier fares.
    """
    earlier_indices = {}
    pairs = []
    lookups = 0

    for j, fare in enumerate(fares):
        complement = budget - fare

        # Check whether the required complement appeared earlier.
        lookups += 1
        matching_indices = earlier_indices.get(complement, [])  # # Uses a dictionary to find matching earlier fares.

        for i in matching_indices:  # Find all index pairs whose fares add up to the budget.
            pairs.append((i, j))

        # Store the current fare and its index for future matches.
        if fare not in earlier_indices:
            earlier_indices[fare] = []

        earlier_indices[fare].append(j)

    pairs.sort()

    return pairs, lookups  # Returns (pairs, lookups).


def cosine_similarity(a, b):
    dot_product = sum(x * y for x, y in zip(a, b))

    magnitude_a = math.sqrt(sum(x * x for x in a))
    magnitude_b = math.sqrt(sum(y * y for y in b))

    if magnitude_a == 0 or magnitude_b == 0:
        return 0.0

    return dot_product / (magnitude_a * magnitude_b) # cosine similarity formula