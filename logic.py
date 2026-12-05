def binary_search_trace(values, target):
    if any(values[i] > values[i + 1] for i in range(len(values) - 1)):
        raise ValueError("Input must be sorted in ascending order.")

    low, high = 0, len(values) - 1
    steps = []

    while low <= high:
        mid = (low + high) // 2
        value = values[mid]

        step = {
            "low": low,
            "high": high,
            "mid": mid,
            "value": value
        }

        if value == target:
            step["decision"] = "found"
            steps.append(step)
            return steps, mid

        if value < target:
            step["decision"] = "right"
            low = mid + 1
        else:
            step["decision"] = "left"
            high = mid - 1

        steps.append(step)

    return steps, None
