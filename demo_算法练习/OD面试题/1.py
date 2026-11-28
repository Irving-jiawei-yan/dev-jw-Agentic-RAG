# 题目描述:某科技公司为全体员工配备了A编程助手，系统会自动记录员工每次使用消耗的token数量。
# 每条消耗记录包含两个字段:员工工号和本次消耗的token数量。
# 请你根据消耗记录，统计每位员工的token总消耗量，并返回总消耗量最高的K名员工的工号。

# 输入:
# Records:记录列表，其中每条记录为 [empld, tokens],分别表示员工工号和token消耗数量,
# 1<= Records.length <=10^5,1<= empld <= 10^5；10^5,1 <= tokens <= 10^4;
# K:整数，表示需返回的员工人数，1<=k<=10^5;

# 输出:
# 返回消耗量排名前K的员工工号列表，按消耗量从高到低排列;若多名员工的消耗量相同，则按工号从小到大排列。
# 如果K大于员工总数，返回所有员工。


from typing import List
from collections import defaultdict

class Solution:
    def topKEmployees(self, records: List[List[int]], k: int) -> List[int]:
        # 1. 统计每位员工的总 token 消耗量
        total = defaultdict(int)
        for emp_id, tokens in records:
            total[emp_id] += tokens
        
        # 2. 排序：先按消耗量降序，再按工号升序
        sorted_emps = sorted(total.items(), key=lambda x: (-x[1], x[0]))
        
        # 3. 取前 k 个工号
        res = [emp_id for emp_id, _ in sorted_emps[:k]]
        return res


# 本地测试代码（在线笔试通常不需要，但这里保证能直接运行检测）
if __name__ == "__main__":
    sol = Solution()
    # 示例1
    records1 = [[1,100],[2,200],[1,50],[3,150],[2,100]]
    k1 = 2
    print(sol.topKEmployees(records1, k1))  # 期望输出 [2, 1]
    
    # 示例2
    records2 = [[101,500],[102,300],[103,300],[101,100],[104,700]]
    k2 = 3
    print(sol.topKEmployees(records2, k2))  # 期望输出 [104, 101, 102]