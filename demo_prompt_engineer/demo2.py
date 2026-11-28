# class Test(object):
#     def __init__(self, name):
#         self.name = name

#     def __str__(self):
#         return f"Test({self.name})"

#     def __or__(self, other):
#         return MySequence(self, other)


# class MySequence(object):
#     def __init__(self, *args):
#         self.sequence = []
#         for arg in args:
#             self.sequence.append(arg)

#     def __or__(self, other):
#         self.sequence.append(other)
#         return self

#     def run(self):
#         for arg in self.sequence:
#             print(arg)


# if __name__ == "__main__":
#     a = Test("a")
#     b = Test("b")
#     c = Test("c")
#     e = Test("e")
#     f = Test("f")

#     d = a | b | c | e | f
#     d.run()
#     print(type(f ))
#     print(type(d))


import torch

print(torch.cuda.is_available())