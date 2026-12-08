def saw_compare(rows, weights, directions):
    """Simple SAW method for comparing clinics using user-entered criteria."""
    if not rows:
        return []

    weight_sum = sum(float(value) for value in weights.values())
    if weight_sum <= 0:
        raise ValueError("Критерий салмақтарының қосындысы нөлден үлкен болуы керек.")

    result = []
    for row in rows:
        score = 0.0
        details = []
        for key, raw_weight in weights.items():
            values = [float(item[key]) for item in rows if item.get(key) is not None]
            if not values or row.get(key) is None:
                continue
            value = float(row[key])
            weight = float(raw_weight) / weight_sum
            direction = directions.get(key, "max")
            if direction == "max":
                best = max(values)
                normalized = value / best if best else 0.0
            else:
                best = min(values)
                if value == 0:
                    normalized = 1.0 if best == 0 else 0.0
                else:
                    normalized = best / value
            score += normalized * weight
            details.append(f"{key}: {normalized:.3f} × {weight:.2f}")
        result.append({"name": row.get("name", ""), "score": score, "details": details})

    return sorted(result, key=lambda item: item["score"], reverse=True)
