def max_request_in_window(input_str: str) -> int: 
    parts = input_str.split() 
    if not parts:
        return 0 
    window_ms = int(parts[0]) 
    if window_ms == 0 or len(parts) < 4: 
        return 0 
    timestamps = [] 
    for i in range(1, len(parts), 3): 
        if i + 2 >= len(parts): 
            break 
        ts = int(parts[i+2]) 
        timestamps.append(ts) 
        n = len(timestamps) 
        max_cnt = 0 
        right = 0 
        for left in range(n): 
            while right < n and timestamps[right] < timestamps[left] + window_ms: 
                right += 1 
                max_cnt = max(max_cnt, right - left) 
                return max_cnt

if __name__ == "__main__": 
    s = input().strip() 
    print(max_request_in_window(s))
