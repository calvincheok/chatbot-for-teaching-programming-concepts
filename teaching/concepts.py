"""Programming concepts the chatbot teaches (proposal Section 3.1, Table 3.1).

The first three were enabled for the FYP1 prototype; Functions and Scope was
added in FYP2 Sprint 5. The last two are planned for Sprint 6.

focus  what diagnostic questions 2 and 3 ask about (question 1 is always about
       programming experience). Each has two versions: "new" for someone who
       has never coded (everyday words, no jargon) and "experienced" for
       someone who has (a short piece of code to reason about).
parts  the lesson is taught in these parts, one at a time, each ending with
       a small question for the learner.
"""

CONCEPTS = {
    "variables": {
        "title": "Variables and Data Types",
        "subtopics": "integers, floats, strings, booleans, type conversion",
        "enabled": True,
        "focus": [
            {"new": "Ask how they think an app remembers something, such as a player's score or their name, in their own words.",
             "experienced": "Show two or three lines that assign and then reassign a variable, and ask what gets printed."},
            {"new": "Ask whether they think a computer treats the number 5 and the word \"five\" the same way, and why.",
             "experienced": "Ask what type a few values are, such as 3.5, \"7\" and True."},
        ],
        "parts": [
            "what a variable is: a name that holds a value, assigning with =, and reassigning",
            "the four basic types: int, float, str and bool, and how to check one with type()",
            "type conversion with int(), float() and str(), and why \"5\" + 5 is an error",
        ],
    },
    "operators": {
        "title": "Operators",
        "subtopics": "arithmetic, comparison, logical operators",
        "enabled": True,
        "focus": [
            {"new": "Ask how they would work out how many sweets each friend gets, and how many are left over, if 7 sweets are shared between 2 friends.",
             "experienced": "Ask them to predict what 7 / 2, 7 // 2 and 7 % 2 give in Python."},
            {"new": "Ask how they would decide whether someone can enter a film that needs them to be at least 18 AND have a ticket.",
             "experienced": "Ask what 5 > 3 and not 2 > 4 gives in Python."},
        ],
        "parts": [
            "arithmetic operators: + - * /, plus // (floor division), % (remainder) and ** (power)",
            "comparison operators: == != < > <= >=, which give True or False, and = versus ==",
            "logical operators: and, or, not, for combining conditions",
        ],
    },
    "control_flow": {
        "title": "Control Flow",
        "subtopics": "if/else statements, for loops, while loops",
        "enabled": True,
        "focus": [
            {"new": "Ask how they decide each morning whether to bring an umbrella, as a step-by-step rule.",
             "experienced": "Show a short if / elif / else block and ask which line gets printed for a given value."},
            {"new": "Ask how they would tell someone to do 10 push-ups without saying \"do a push-up\" ten times.",
             "experienced": "Ask how many times a for loop over range(1, 5) runs, and which numbers it goes through."},
        ],
        "parts": [
            "if, elif and else: making decisions, and why indentation matters",
            "for loops and range(): repeating a known number of times",
            "while loops: repeating while a condition is true, and avoiding infinite loops",
        ],
    },
    # FYP2, Sprint 5 (FR9).
    "functions": {
        "title": "Functions and Scope",
        "subtopics": "parameters, return values, local vs. global scope",
        "enabled": True,
        "focus": [
            {"new": "Ask them to think of a recipe they make again and again, such as a cup of tea, and what they would need to give it each time and what they get at the end.",
             "experienced": "Show a short function with one parameter that returns a value, and ask what a call to it prints."},
            {"new": "Ask whether a note written on the whiteboard in one classroom can be read by someone in a different classroom, and why.",
             "experienced": "Show a variable that is assigned inside a function and printed outside it, and ask what gets printed."},
        ],
        "parts": [
            "defining a function with def and calling it, and why functions save repeating the same code",
            "parameters and return values: handing values in and getting a result back, and return versus print",
            "scope: local variables exist only inside their function, global variables, and changing a global from inside a function",
        ],
    },
    "oop": {"title": "Object-Oriented Programming Basics", "subtopics": "classes, objects, attributes, methods", "enabled": False, "focus": [], "parts": []},
    "data_structures": {"title": "Introductory Data Structures", "subtopics": "lists, indexing, iteration", "enabled": False, "focus": [], "parts": []},
}
