# 给你一个整数数组 arr 和一个整数 k 。现需要从数组中 恰好 移除 k 个元素，请找出移除后数组中不同整数的最少数目。
# 示例 1：
# 输入：arr = [5,5,4], k = 1
# 输出：1
# 解释：移除 1 个 4 ，数组中只剩下 5 一种整数。
# 示例 2：
# 输入：arr = [4,3,1,1,3,3,2], k = 3
# 输出：2
# 解释：先移除 4、2 ，然后再移除两个 1 中的任意 1 个或者三个 3 中的任意 1 个，最后剩下 1 和 3 两种整数。




from collections import defaultdict
from re import X
from traceback import print_tb


def return_min(arr:list,k:int):
    dict_num = defaultdict(int)
    for i in arr:
        dict_num[i] += 1 

    num_sorted = sorted(dict_num.items(),key= lambda x : x[1] )
    total = len(num_sorted)
    for i in num_sorted:
        if i[1] <= k:
            k = k-i[1]
            total -= 1
        else:
            break
    return total






if __name__ == "__main__":
    arr ,k = [4,3,1,1,3,3,2] , 3
    total = return_min(arr=arr,k=k)
    print(total)


    arr , k = [5,5,4],  1
    total = return_min(arr=arr,k=k)
    print(total)
