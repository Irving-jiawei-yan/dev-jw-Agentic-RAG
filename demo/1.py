n = 8
k = 6


def permute(n,tup:list)-> list:
    l = tup[:n]
    l1 = []
    l2 = []
    l3 = []
    l4 = []
    for i in l:
        i = int(i)
        if abs(i) < 100:
            l1.append(i)
        elif 100 <= abs(i) < 1000:
            l2.append(i)
        elif 1000 <= abs(i) < 10000:
            l3.append(i)
        else:
            l4.append(i)
    return [sum(l1),sum(l2),sum(l3),sum(l4)]

from langchain.agents import initialize_agent