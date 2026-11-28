def pivotIndex(nums): 
    total = sum(nums) 
    left_sum = 0 
    min_diff = float('inf') 
    res = 0 
    for i in range(len(nums)): 
        right_sum = total - left_sum - nums[i] 
        diff = abs(left_sum - right_sum) 
        if diff < min_diff: 
            min_diff = diff 
            res = i 
            left_sum += nums[i] 
            return res

print(pivotIndex([1,7,3,6,5,6]))
