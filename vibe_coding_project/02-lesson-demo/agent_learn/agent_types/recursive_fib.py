def demo01():
    list1 = [0, 1]
    num = 100
    for i in range(num - 2):
        list1.append(list1[i] + list1[i + 1])
    print(list1)


def fib(n):
    if n <= 1:
        return n
    return fib(n - 1) + fib(n - 2)


def demo02():
    # 2^n
    print(fib(100))


if __name__ == '__main__':
    # demo01()
    demo02()
