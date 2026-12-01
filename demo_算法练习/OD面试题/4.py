# 给定一个经过编码的字符串，返回它解码后的字符串。

# 编码规则为: k[encoded_string]，表示其中方括号内部的 encoded_string 正好重复 k 次。注意 k 保证为正整数。

# 你可以认为输入字符串总是有效的；输入字符串中没有额外的空格，且输入的方括号总是符合格式要求的。

# 此外，你可以认为原始数据不包含数字，所有的数字只表示重复的次数 k ，例如不会出现像 3a 或 2[4] 的输入。

# 示例：
# 输入：s = "3[a]2[bc]"
# 输出："aaabcbc"

# 输入：s = "3[a2[c]]"
# 输出："accaccacc"

# 输入：s = "abc3[cd]xyz"
# 输出："abccdcdcdxyz"


# 提示：

# 1 <= s.length <= 30
# s 由小写英文字母、数字和方括号 '[]' 组成
# s 保证是一个 有效 的输入。
# s 中所有整数的取值范围为 [1, 300] 

# 这道题是经典的字符串解码问题，核心是处理方括号的嵌套结构。用栈来解决最合适：

# 遍历字符串，遇到 ] 时，弹出栈中元素直到遇到 [，得到需要重复的子串
# 再弹出数字部分，得到重复次数
# 将子串重复对应次数后重新压入栈
# 最后栈中剩余元素拼接起来就是结果




def stack_output(s):
    stack = []
    for str in s:
        if str == "]":
            sub = ""
            while stack[-1] != "[":  # 
                sub = stack.pop() + sub
            stack.pop()
            num = 0
            if stack[-1].isdigit():
                num += int(stack.pop())
            stack.append(num * sub)

        else:
            stack.append(str)
    stack = "".join(stack)
    return stack

if __name__ == "__main__":
    input_str = "3[a2[c]]"
    print("3[a2[c]]:" , stack_output(input_str))

    
    input_str = "3[a]2[bc]"
    print("3[a]2[bc]:" , stack_output(input_str))

    
    input_str = "abc3[cd]xyz"
    print("abc3[cd]xyz:" , stack_output(input_str))
