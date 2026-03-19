# Test file with intentional formatting violations
def badly_formatted_function(x, y, z):
    result = x + y + z
    if result > 10:
        print("Result is greater than 10")
    return result


class PoorlyFormattedClass:
    def __init__(self, name, age):
        self.name = name
        self.age = age

    def get_info(self):
        return f"{self.name} is {self.age} years old"
