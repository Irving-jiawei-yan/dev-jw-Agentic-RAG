# 题目描述:某公司维护着一个大型代码仓库，每天产生大量代码提交(commit)，需要快速定位哪一次提交首次引入性能异常波动问题。
# 性能异常分析方式:从某个commit开始，观察连续w个性能分数(performance Sc0re)，如果观察窗口内最大性能分数与
# 最小性能分数差值超过阈值threshold，则认为出现了性能异常
# 当前给定一组commit记录，请找到第一个性能异常的窗口，并返回该窗口的起始commitid，若不存在返回-1。

# 输入:
# commit列表:一维数组，数组成员commit id为正整数，递增排不保证连续，2<=列表长度<=10^5;
# performanceScore列表:一维数组，数组成员表示与commit 列表下标一-对应id的性能分数;
# w:正整数，表示窗口区间大小，1≤w≤n;
# threshold:非负整数，表示性能阈值，0 <=threshold <=10^6;
# 补充说明:

# 输出:第一个性能异常窗口的起始commitid;若不存在则输出-1。

from typing import List

class Solution:
    def findFirstBadCommit(self , ids: List[int], scores: List[int], windowSize: int, threshold: int) -> int:
        n = len(scores)
        for i in range(n - windowSize + 1):
            window_scores = scores[i:i + windowSize]
            max_score = max(window_scores)
            min_score = min(window_scores)
            # 如果当前窗口的最大和最小性能分数之差超过阈值，返回窗口起始commit id
            if max_score - min_score > threshold:
                return ids[i]
        # 如果所有窗口都没有问题，返回-1
        return -1

# 示例测试
ids = [100, 101, 102, 103, 104, 105]
scores = [95, 96, 97, 70, 40, 10]
windowSize = 3
threshold = 20

solution = Solution()
print(solution.findFirstBadCommit(ids, scores, windowSize, threshold))  # 预期输出: 101