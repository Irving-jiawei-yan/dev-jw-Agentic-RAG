# 给出一个m"n矩阵(1<=m,n<=30)，矩形中每个单元格的面积为1，矩阵中的元素均为整数，请求出矩阵中同元索的
# 最大矩阵面积。(不考虑有多个相同面积的情形）
# 说明:矩阵中“1“区域全部为相同的元素1，面积是6，2“区域全部为相同的元素2，面积是16，“3°区域混杂了1和3，
# 因此不能算为同元素矩阵，因此正确的输出为16。

# 输入:
# 二维数组，表示m*n的矩阵，数组内元素均为整数，0<=数组内元素<=5000。

# 输出:
# 同元素的最大矩阵面积。

def solve(matrix):
    if not matrix or not matrix[0]:
        return 0
    
    m = len(matrix)
    n = len(matrix[0])
    max_area = 0
    
    # 遍历每个起点
    for i in range(m):
        for j in range(n):
            target = matrix[i][j]
            
            # 枚举矩形右下角
            for i2 in range(i, m):
                for j2 in range(j, n):
                    # 检查矩形(i,j)到(i2,j2)是否全是target
                    valid = True
                    for x in range(i, i2 + 1):
                        for y in range(j, j2 + 1):
                            if matrix[x][y] != target:
                                valid = False
                                break
                        if not valid:
                            break
                    
                    if valid:
                        # 计算面积
                        area = (i2 - i + 1) * (j2 - j + 1)
                        max_area = max(max_area, area)
                    else:
                        break  # 该行已无效，跳出列循环
    
    return max_area


# 测试用例
test_matrix = [[1,3,1,0,0],
               [1,4,1,1,1],
               [1,5,6,7,1],
               [1,0,0,1,0]]
result = solve(test_matrix)
print(result)  # 输出: 4