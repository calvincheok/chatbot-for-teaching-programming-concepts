"""Pre-written content for the fake tutor, one entry per enabled topic.

This is test content standing in for a real model, not part of the teaching
design. It is plain data (strings, lists, dicts) so that build_pages.py can
copy it into the GitHub Pages version unchanged.

Each topic has:
  diagnostic  question 1, then questions 2 and 3 in two versions: "new" for
              someone who has never coded and "experienced" for someone who has
  classify    for questions 2 and 3: what a reasonable answer looks like, and
              the gap recorded if it's missing
  parts       the lesson parts for each level. Each part has the teaching text,
              a small question, the pattern for a right answer, feedback for a
              right or wrong answer, and a second explanation ("again") for when
              the learner is confused
  faq         answers to a few common questions
  summary     the recap after the last part
  checks      check questions after the lesson, each about something taught

Patterns are regular expressions matched against the learner's message in
lower case. They only use syntax that works the same in Python and
JavaScript. Number answers use (^|[^\\d.])N(?!\\.?\\d) so that, for example,
"3" matches but "3.5" and "13" do not.
"""

EXPERIENCE_QUESTION = ("Before we start, have you written any code before, in Python or any other language? "
                       "Tell me a little about it.")

PATTERNS = {
    "confused": r"\b(not really|confus\w*|(don'?t|do not|didn'?t|doesn'?t)\s+(really\s+|quite\s+)?(get|understand|make sense)|lost|huh)\b|不懂|不明白",
    "only_agreeing": r"^\s*(yes|yep|yeah|ok|okay|got it|makes sense|i understand|understood|clear|sure|cool|nice)[\s.!]*$",
    "experience": r"\b(yes|python|java|javascript|c\+\+|html|scratch|coded|coding|course|project|programm\w*)\b",
    "no_experience": r"\b(no|never|none|nope|not really|first time)\b",
}

UNKNOWN_QUESTION = ("*(Fake tutor: the real model will answer this question. "
                    "The fake one only knows a few common questions about this topic.)*")

AFTER_LESSON = "You've finished this lesson. Ask me anything else about it, or go back to the topic list to pick another one."

TOPICS = {
    # ------------------------------------------------------------------
    "variables": {
        "diagnostic": [
            EXPERIENCE_QUESTION,
            {"new": "When a game remembers your score, or an app remembers your name, how do you think it keeps that information?",
             "experienced": "What do you think this prints?\n\n```python\nscore = 10\nscore = 25\nprint(score)\n```"},
            {"new": "Do you think a computer treats the number `5` and the word `\"five\"` the same way? Why or why not?",
             "experienced": "Quick one: what type is each of these values in Python? `3.5`, `\"7\"` and `True`"},
        ],
        "classify": [
            {"pattern": r"\b(store|stores|save|saves|remember\w*|memory|variable|box|label|hold|holds|keep|keeps|data|value)\b|(^|[^\d.])25(?!\.?\d)",
             "gap": "what a variable is"},
            {"pattern": r"\b(no|not|different\w*|number|text|word|float|str|string|bool\w*|int)\b",
             "gap": "the basic data types"},
        ],
        "parts": {
            "beginner": [
                {"teach": "**Part 1: A variable is a labelled box**\n\nThink of a game that keeps your score. The game needs somewhere to keep that number, and a name so it can find it again. That's a **variable**: a name with a value stored in it.\n\nIn Python, `=` means \"put this value into the box\":\n\n```python\nscore = 0\nscore = 10\nprint(score)   # 10\n```\n\nThe second line doesn't add a new box. It takes the old 0 out and puts 10 in. A variable holds **one value at a time**, so the newest value wins.\n\nYou can pick almost any name, like `player_name` or `lives`.",
                 "question": "Your turn: what do you think this prints?\n\n```python\ncoins = 3\ncoins = 7\nprint(coins)\n```",
                 "answer": r"(^|[^\d.])7(?!\.?\d)|\bseven\b",
                 "right": "Exactly, `7`! The second line replaced the 3, so only 7 is left in the box.",
                 "wrong": "It prints `7`. `coins = 7` replaces whatever was in the box before, so the 3 is gone. A variable only ever holds its newest value.",
                 "again": "**Another way to see it: your phone contacts**\n\nYour phone saves \"Mum\" with a number under it. When Mum gets a new number, you edit the contact: the name stays the same, but the old number is replaced. A variable works the same way. The name stays, and `=` puts in a new value."},
                {"teach": "**Part 2: Values come in different types**\n\nPicture an online shop's product page. It shows a name, a price, how many are left, and whether it's in stock. Python stores each of those as a different **type**:\n\n```python\nitem = \"Water bottle\"   # str: text, inside quotes\nprice = 12.90            # float: a number with a decimal point\nstock = 5                # int: a whole number\nin_stock = True          # bool: True or False\n```\n\nThe type tells Python what it can do with the value. You can do maths with `5` and `12.90`, but not with the text `\"Water bottle\"`.\n\nTo check a type, use `type()`:\n\n```python\nprint(type(price))   # <class 'float'>\n```",
                 "question": "Your turn: what type do you think `2.5` is?",
                 "answer": r"\b(float|decimal)\b",
                 "right": "Yes, it's a `float`, because it has a decimal point.",
                 "wrong": "It's a `float`. Any number with a decimal point, like `2.5` or even `3.0`, is a float. Whole numbers like `3` are `int`.",
                 "again": "**Another way: kitchen jars**\n\nIn a kitchen you keep rice, water and spices in different containers, because you use them differently. Python does the same with values:\n\n- `int` for whole numbers, like counting apples: `4`\n- `float` for numbers with a decimal point, like a height: `1.65`\n- `str` for text in quotes, like a name: `\"Aina\"`\n- `bool` for yes or no: `True` or `False`"},
                {"teach": "**Part 3: Changing a value's type**\n\nImagine an app asks for your age and you type `19`. Python reads anything you type as **text**, so it actually gets `\"19\"` in quotes. You can't do maths with text:\n\n```python\nage = \"19\"\nprint(age + 1)   # error: can't add text and a number\n```\n\nThe fix is to **convert** it first:\n\n```python\nage = int(\"19\")\nprint(age + 1)   # 20\n```\n\n- `int()` turns a value into a whole number\n- `float()` turns it into a decimal number\n- `str()` turns it into text\n\nThis also explains why `\"5\" + 5` gives an error: one is text and the other is a number.",
                 "question": "Your turn: what do you think `int(\"4\") + 1` gives?",
                 "answer": r"(^|[^\d.])5(?!\.?\d)|\bfive\b",
                 "right": "Correct, `5`! `int(\"4\")` turns the text into the number 4, then 4 + 1 is 5.",
                 "wrong": "It gives `5`. `int(\"4\")` turns the text `\"4\"` into the number 4, and then it's normal maths: 4 + 1 = 5.",
                 "again": "**Another way: a price tag**\n\nA price tag that says \"RM4\" describes a number, but you can't put the tag itself into a calculator. You read it and type the number in. Text like `\"4\"` is the tag. `int(\"4\")` reads it and gives you the real number 4, and then you can do maths with it."},
            ],
            "some_experience": [
                {"teach": "**Part 1: Names are bound to values**\n\nIn Python, `=` **binds a name to a value**. The name has no fixed type or size; it just refers to whatever value it was last given.\n\n```python\nlevel = 1\nlevel = level + 1\nprint(level)   # 2\n```\n\nThe right side is worked out first (1 + 1), then `level` is re-bound to the result.\n\nAssigning one variable to another copies the reference, not a link between the names:\n\n```python\na = 5\nb = a\na = 6\nprint(a, b)   # 6 5\n```\n\nAfter `a = 6`, `a` points to a new value. `b` still points to 5.",
                 "question": "Your turn: what does this print?\n\n```python\nx = 5\ny = x\nx = 6\nprint(y)\n```",
                 "answer": r"(^|[^\d.])5(?!\.?\d)|\bfive\b",
                 "right": "Right, `5`. `y` was bound to 5, and re-binding `x` later doesn't change it.",
                 "wrong": "It prints `5`. `y = x` makes `y` refer to the value 5. Then `x = 6` only moves `x` to a new value. `y` isn't tied to `x`, so it stays 5.",
                 "again": "**Another angle: sticky notes**\n\nThink of names as sticky notes on values. `y = x` puts a second note on the value 5. `x = 6` peels the `x` note off and sticks it on 6. The `y` note is still on 5."},
                {"teach": "**Part 2: Types belong to values**\n\nPython is **dynamically typed**: values have types, names don't. The four basic ones:\n\n```python\ncount = 3          # int\nprice = 4.50       # float\nname = \"Ali\"       # str\nactive = True      # bool (capital T, no quotes)\n```\n\nA few things that catch people out:\n\n- `/` always returns a `float`: `10 / 2` is `5.0`\n- `\"3\"` is a `str`, not an `int`, because of the quotes\n- `True` and `False` must be capitalised\n\nUse `type()` to check:\n\n```python\nprint(type(10 / 2))   # <class 'float'>\n```",
                 "question": "Your turn: what type does `type(7 // 2)` report?",
                 "answer": r"\bint\b|integer",
                 "right": "Yes, `int`. `//` is floor division, so with two ints it gives a whole number (3).",
                 "wrong": "It's `int`. Unlike `/`, the `//` operator does floor division, so `7 // 2` is the whole number 3, an `int`.",
                 "again": "**Another angle: ask Python**\n\nWhen you're unsure, `type()` gives the answer. `type(3)` is `int`, `type(3.0)` is `float`, `type(\"3\")` is `str`. The quotes and the decimal point are what decide it, not how the value looks."},
                {"teach": "**Part 3: Converting between types**\n\nInput from users, files or web forms usually arrives as `str`, so you convert before doing maths:\n\n```python\nqty = int(\"3\")\nprice = float(\"2.50\")\nprint(qty * price)   # 7.5\n```\n\nCommon mistakes:\n\n- `int(\"3.5\")` raises a `ValueError`. Use `float()` first, then `int()` if you need it.\n- `\"5\" + 5` raises a `TypeError`: Python won't guess what you meant.\n- `str()` is for building text: `\"Total: \" + str(7.5)`\n\nAnd `+` behaves differently by type: `5 + 5` is `10`, but `\"5\" + \"5\"` is `\"55\"`.",
                 "question": "Your turn: what does `str(4) + \"4\"` give?",
                 "answer": r"(^|[^\d.])44(?!\.?\d)",
                 "right": "Correct, `\"44\"`. Both sides are text, so `+` joins them.",
                 "wrong": "It gives `\"44\"`. `str(4)` turns 4 into the text `\"4\"`, and `+` on two strings joins them instead of adding.",
                 "again": "**Another angle: + depends on the types**\n\nPython looks at both sides of `+`. Two numbers: it adds. Two strings: it joins. One of each: it stops with an error. Converting with `int()`, `float()` or `str()` is how you tell Python which one you want."},
            ],
        },
        "faq": [
            [["float", "decimal"], "A `float` is a number with a decimal point, like `2.5` or even `3.0`. Dividing with `/` always gives a float, so `10 / 2` is `5.0`."],
            [["string", "str", "quote", "text"], "A string (`str`) is text inside quotes. `'hi'` and `\"hi\"` are the same. Without quotes, Python reads the word as a variable name instead."],
            [["bool", "true", "false"], "A `bool` is either `True` or `False`, with a capital first letter and no quotes. You'll use them a lot with `if` statements later."],
            [["name", "naming", "call"], "Variable names can use letters, digits and underscores, but can't start with a digit or contain spaces. Python style is lowercase with underscores, like `student_name`."],
            [["convert", "int(", "change"], "Use `int()`, `float()` or `str()` to convert. For example, `int(\"19\")` gives the number `19`. Converting text that isn't a number, like `int(\"abc\")`, causes an error."],
            [["type(", "type", "check"], "`type()` tells you a value's type. For example, `print(type(3.5))` shows `<class 'float'>`."],
        ],
        "summary": "That's the whole lesson! Key ideas: a variable is a name that holds one value at a time, every value has a type (`int`, `float`, `str` or `bool`), and `int()`, `float()` and `str()` convert between them.",
        "checks": [
            {
                "question": "Quick check: what type is the value `\"42\"` (with the quotes)?",
                "answer": r"\b(str|string|text)\b",
                "right": "Correct. The quotes make it a `str`, even though it looks like a number. `int(\"42\")` would turn it into the number 42.",
                "wrong": "Not quite. Because of the quotes, `\"42\"` is a `str` (text), not a number. Think of the quotes as a name tag that says \"this is text\". Without the quotes, `42` would be an `int`.",
            },
            {
                "question": "Quick check: what does this print?\n\n```python\nx = 5\nx = 8\nprint(x)\n```",
                "answer": r"(^|[^\d.])8(?!\.?\d)",
                "right": "Yes, `8`. The second line replaces the value in `x`, so the 5 is gone.",
                "wrong": "It prints `8`. A variable holds one value at a time. `x = 8` replaces the old value 5, like taking the old item out of the box and putting a new one in.",
            },
            {
                "question": "Quick check: what type is `True`?",
                "answer": r"\b(bool|boolean)\b",
                "right": "Correct, it's a `bool`. A bool can only be `True` or `False`.",
                "wrong": "It's a `bool` (short for boolean). A bool is a yes-or-no value, and it can only be `True` or `False`. Note there are no quotes: `\"True\"` with quotes would be a `str`.",
            },
            {
                "question": "Quick check: what does `int(\"7\") + 3` give?",
                "answer": r"(^|[^\d.])10(?!\.?\d)",
                "right": "Correct, `10`. `int(\"7\")` turns the text into the number 7, then 7 + 3 is 10.",
                "wrong": "It gives `10`. `int(\"7\")` converts the text \"7\" into the number 7, and then normal maths happens: 7 + 3 = 10. Without `int()`, `\"7\" + 3` would cause an error, because Python won't add text and a number.",
            },
        ],
    },
    # ------------------------------------------------------------------
    "operators": {
        "diagnostic": [
            EXPERIENCE_QUESTION,
            {"new": "If you share 7 sweets equally between 2 friends, how many does each friend get, and how many are left over?",
             "experienced": "What do you think `7 / 2`, `7 // 2` and `7 % 2` give in Python?"},
            {"new": "A film needs you to be at least 18 **and** have a ticket. Someone is 20 but has no ticket. Can they go in? How did you decide?",
             "experienced": "Quick one: is `5 > 3 and not 2 > 4` True or False?"},
        ],
        "classify": [
            {"pattern": r"3\.5|remainder|left|(^|[^\d.])1(?!\.?\d)", "gap": "arithmetic operators such as / and %"},
            {"pattern": r"\b(both|and|true|ticket|no|can'?t|cannot)\b", "gap": "comparison and logical operators"},
        ],
        "parts": {
            "beginner": [
                {"teach": "**Part 1: Doing maths**\n\nOperators are the buttons on Python's calculator. Picture sharing 7 sweets between 2 friends:\n\n```python\nprint(7 / 2)    # 3.5  exact share, if you could cut sweets\nprint(7 // 2)   # 3    sweets each, whole sweets only\nprint(7 % 2)    # 1    sweets left over\n```\n\n- `+` `-` `*` add, subtract and multiply, as usual\n- `/` divides and always gives a decimal\n- `//` divides and drops the decimal part\n- `%` gives the **remainder**, what's left over\n- `**` means \"to the power of\": `2 ** 3` is 8\n\n`%` is handy in real programs: a number is even if `n % 2` is 0.",
                 "question": "Your turn: what do you think `9 % 4` gives?",
                 "answer": r"(^|[^\d.])1(?!\.?\d)|\bone\b",
                 "right": "Exactly, `1`. 4 fits into 9 twice (that's 8), and 1 is left over.",
                 "wrong": "It gives `1`. `%` is the remainder: 4 fits into 9 twice, which uses 8, and 9 - 8 leaves 1.",
                 "again": "**Another way: packing eggs**\n\nYou have 9 eggs and boxes that hold 4. `9 // 4` is how many full boxes you can pack: 2. `9 % 4` is how many eggs don't fit in a full box: 1. `9 / 4` is the exact number of boxes, 2.25, if you could have part of a box."},
                {"teach": "**Part 2: Asking yes-or-no questions**\n\nGames do this all the time: \"Is your score at least 50? Then unlock the next level.\" In Python, a **comparison** asks a question and answers `True` or `False`:\n\n```python\nscore = 60\nprint(score >= 50)   # True\nprint(score == 100)  # False\n```\n\n- `==` is equal to, `!=` is not equal to\n- `<` `>` less than, greater than\n- `<=` `>=` less or equal, greater or equal\n\nWatch out: one `=` **stores** a value (`score = 60`). Two `==` **compares** (`score == 60`). Mixing them up is one of the most common beginner mistakes.",
                 "question": "Your turn: what does `print(3 > 5)` show?",
                 "answer": r"^(?!.*\btrue\b).*\b(false|no)\b",
                 "right": "Right, `False`. 3 is not greater than 5.",
                 "wrong": "It shows `False`. The question `3 > 5` asks \"is 3 greater than 5?\", and the answer is no, which Python writes as `False`.",
                 "again": "**Another way: a bouncer at the door**\n\nA comparison is like a bouncer checking one rule. \"Are you 18 or older?\" is `age >= 18`. The bouncer only ever says yes or no, and in Python that's `True` or `False`."},
                {"teach": "**Part 3: Combining questions**\n\nReal decisions often have more than one rule. To see a film you need to be 18 or older **and** have a ticket:\n\n```python\nage = 20\nhas_ticket = False\nprint(age >= 18 and has_ticket)   # False\nprint(age >= 18 or has_ticket)    # True\n```\n\n- `and`: True only if **both** sides are True\n- `or`: True if **at least one** side is True\n- `not`: flips it, so `not True` is `False`\n\nA good habit is to read your code out loud: \"age is at least 18 and has a ticket\".",
                 "question": "Your turn: what does this print?\n\n```python\nhas_ticket = True\nis_adult = False\nprint(has_ticket or is_adult)\n```",
                 "answer": r"^(?!.*\bfalse\b).*\b(true|yes)\b",
                 "right": "Yes, `True`. With `or`, one True side is enough.",
                 "wrong": "It prints `True`. `or` only needs one side to be True, and `has_ticket` is True. With `and`, it would have been False.",
                 "again": "**Another way: two light switches**\n\n`and` is a lamp wired so both switches must be on. `or` is a lamp that turns on if either switch is on. `not` is a switch that does the opposite of what it says."},
            ],
            "some_experience": [
                {"teach": "**Part 1: Arithmetic, with Python's details**\n\n```python\nprint(7 / 2)    # 3.5   true division, always a float\nprint(7 // 2)   # 3     floor division\nprint(7 % 2)    # 1     remainder\nprint(2 ** 10)  # 1024  power\n```\n\nThings that differ from other languages:\n\n- `/` returns a `float` even when it divides exactly: `6 / 2` is `3.0`\n- `//` **rounds down**, towards negative infinity: `-7 // 2` is `-4`, not `-3`\n- `%` takes the sign of the right side: `-7 % 2` is `1`\n\nPrecedence is as in maths: `**`, then `* / // %`, then `+ -`. Use brackets when in doubt.",
                 "question": "Your turn: what does `-7 // 2` give?",
                 "answer": r"-\s*4(?!\.?\d)",
                 "right": "Correct, `-4`. Floor division rounds down, and -3.5 rounds down to -4.",
                 "wrong": "It's `-4`. `-7 / 2` is -3.5, and `//` always rounds **down** (towards negative infinity), so the result is -4, not -3.",
                 "again": "**Another angle: a number line**\n\nPut -3.5 on a number line. \"Round down\" means move left to the next whole number, which is -4. That's what `//` does every time, for positive and negative numbers alike."},
                {"teach": "**Part 2: Comparisons**\n\nComparisons return a `bool`: `==` `!=` `<` `>` `<=` `>=`.\n\nPython lets you **chain** them, which reads like maths:\n\n```python\nx = 7\nprint(0 < x < 10)    # True, same as 0 < x and x < 10\n```\n\nTwo classic traps:\n\n- `=` assigns, `==` compares\n- floats aren't exact: `0.1 + 0.2 == 0.3` is `False`. Compare with a tolerance, or use `round()`\n\nStrings compare too, letter by letter: `\"apple\" < \"banana\"` is `True`.",
                 "question": "Your turn: what does this print?\n\n```python\nx = 5\nprint(1 < x < 5)\n```",
                 "answer": r"^(?!.*\btrue\b).*\bfalse\b",
                 "right": "Right, `False`. `x < 5` fails, because 5 is not less than 5.",
                 "wrong": "It prints `False`. The chain means `1 < x and x < 5`. The first part is True, but `5 < 5` is False, so the whole thing is False.",
                 "again": "**Another angle: expand the chain**\n\nRewrite `1 < x < 5` as `1 < x and x < 5`, then check each part on its own with x = 5. If any part fails, the whole chain is False."},
                {"teach": "**Part 3: Logical operators**\n\n`and`, `or`, `not` are words in Python, not `&&` `||` `!`.\n\nThey **short-circuit**: Python stops as soon as the answer is known.\n\n```python\nitems = []\nif len(items) > 0 and items[0] == \"pen\":\n    print(\"first item is a pen\")\n```\n\nIf the list is empty, the second part is never run, so there's no error.\n\nPrecedence: `not` first, then `and`, then `or`.\n\nA common bug: `if x == 1 or 2:` is always true, because Python reads it as `(x == 1) or 2`, and `2` counts as true. Write `x == 1 or x == 2`, or `x in (1, 2)`.",
                 "question": "Your turn: what does `print(True or False and False)` show?",
                 "answer": r"^(?!.*\bfalse\b).*\btrue\b",
                 "right": "Correct, `True`. `and` goes first: `False and False` is False, then `True or False` is True.",
                 "wrong": "It shows `True`. `and` is evaluated before `or`, so it's `True or (False and False)`, which is `True or False`, which is `True`.",
                 "again": "**Another angle: add the brackets yourself**\n\nWhen you see `and` and `or` together, add brackets around the `and` part first, like `*` before `+` in maths. Then work it out step by step."},
            ],
        },
        "faq": [
            [["//", "floor"], "`//` divides and drops the decimal part: `7 // 2` is `3`. With negative numbers it rounds down, so `-7 // 2` is `-4`."],
            [["%", "modulo", "mod ", "remainder"], "`%` gives the remainder after dividing: `7 % 2` is `1`. A common use is checking for even numbers: `n % 2 == 0`."],
            [["==", "equal"], "`=` stores a value in a variable (`x = 5`). `==` compares two values and gives `True` or `False` (`x == 5`)."],
            [["**", "power", "square"], "`**` means power: `2 ** 3` is `8`, and `5 ** 2` is `25`."],
            [["/", "divide", "division"], "`/` always gives a `float`, even when it divides exactly: `6 / 2` is `3.0`. Use `//` if you want a whole number."],
            [["and", "or", "not"], "`and` is `True` only if both sides are true. `or` is `True` if at least one side is true. `not` flips `True` to `False` and back."],
        ],
        "summary": "That's the whole lesson! Key ideas: arithmetic operators calculate (`/` always gives a float, `//` drops the decimals, `%` gives the remainder), comparisons give `True` or `False`, and `and`, `or`, `not` combine them.",
        "checks": [
            {
                "question": "Quick check: what does `10 // 3` give?",
                "answer": r"(^|[^\d.])3(?!\.?\d)",
                "right": "Correct, `3`. `//` divides and throws away the decimal part (10 / 3 is 3.33...).",
                "wrong": "It gives `3`. `//` is floor division: it divides, then drops everything after the decimal point. 10 / 3 is 3.33..., so `10 // 3` is `3`. If you wanted the leftover, `10 % 3` would give `1`.",
            },
            {
                "question": "Quick check: what does `17 % 5` give?",
                "answer": r"(^|[^\d.])2(?!\.?\d)",
                "right": "Yes, `2`. 5 goes into 17 three times (that's 15), and 2 is left over.",
                "wrong": "It's `2`. `%` gives the remainder: 5 fits into 17 three times, which uses 15, and 17 - 15 leaves `2`. Think of sharing 17 sweets between 5 friends: each gets 3 and 2 are left over.",
            },
            {
                "question": "Quick check: is `not (3 > 5)` True or False?",
                "answer": r"^(?!.*\bfalse\b).*\btrue\b",
                "right": "Correct, `True`. `3 > 5` is `False`, and `not` flips it to `True`.",
                "wrong": "It's `True`. Work from the inside out: `3 > 5` is `False`, and `not` flips `False` into `True`.",
            },
            {
                "question": "Quick check: what does this print?\n\n```python\nage = 20\nprint(age >= 18 and age < 21)\n```",
                "answer": r"^(?!.*\bfalse\b).*\btrue\b",
                "right": "Yes, `True`. Both comparisons are true (20 >= 18 and 20 < 21), and `and` needs both.",
                "wrong": "It prints `True`. Check each side on its own: `20 >= 18` is `True`, and `20 < 21` is `True`. `and` gives `True` only when both sides are true, which they are here.",
            },
        ],
    },
    # ------------------------------------------------------------------
    "control_flow": {
        "diagnostic": [
            EXPERIENCE_QUESTION,
            {"new": "How do you decide each morning whether to bring an umbrella? Try to say it as a rule, step by step.",
             "experienced": "What do you think this prints?\n\n```python\nscore = 72\nif score >= 80:\n    print(\"A\")\nelif score >= 50:\n    print(\"Pass\")\nelse:\n    print(\"Fail\")\n```"},
            {"new": "If you wanted someone to do 10 push-ups, how would you tell them without saying \"do a push-up\" ten times?",
             "experienced": "How many times does a loop over `range(1, 5)` run, and which numbers does it go through?"},
        ],
        "classify": [
            {"pattern": r"\b(if|when|check\w*|condition\w*|rain\w*|else|otherwise|decid\w*|pass)\b", "gap": "how if statements make decisions"},
            {"pattern": r"\b(loop\w*|repeat\w*|count\w*|times|four)\b|(^|[^\d.])4(?!\.?\d)", "gap": "how loops repeat code"},
        ],
        "parts": {
            "beginner": [
                {"teach": "**Part 1: Making decisions with if**\n\nEvery morning you follow a rule without thinking: *if it's raining, take an umbrella, otherwise don't.* Python writes that rule like this:\n\n```python\nraining = True\nif raining:\n    print(\"Take an umbrella\")\nelse:\n    print(\"Enjoy the sun\")\n```\n\n- `if` checks a condition. If it's `True`, the indented lines under it run.\n- `else` is the \"otherwise\". It runs only when the condition was `False`.\n- Only **one** of the two blocks runs.\n\nThe 4 spaces at the start of a line matter. They tell Python which lines belong to the `if` and which belong to the `else`.",
                 "question": "Your turn: what does this print?\n\n```python\ntemp = 30\nif temp > 25:\n    print(\"hot\")\nelse:\n    print(\"cool\")\n```",
                 "answer": r"^(?!.*\bcool\b).*\bhot\b",
                 "right": "Exactly, `hot`. 30 is greater than 25, so the `if` block runs and the `else` is skipped.",
                 "wrong": "It prints `hot`. Python checks `temp > 25`: 30 is bigger than 25, so the condition is True and the `if` block runs. The `else` block is skipped.",
                 "again": "**Another way: a road junction**\n\nThe `if` is a junction with a sign. If the sign's question is answered yes, you take the left road (the `if` block). If not, you take the right road (the `else` block). You can never drive down both."},
                {"teach": "**Part 2: Repeating with for**\n\nA coach doesn't say \"do a push-up\" ten times. They say \"do 10 push-ups\". A `for` loop is how you say that in Python:\n\n```python\nfor i in range(3):\n    print(\"push-up\", i)\n```\n\nThis prints:\n\n```\npush-up 0\npush-up 1\npush-up 2\n```\n\n- `range(3)` gives the numbers 0, 1, 2. It starts at **0** and stops **before** 3.\n- The indented lines run once for each number.\n- `i` holds the current number each time.\n\nYou can also start somewhere else: `range(1, 4)` gives 1, 2, 3.",
                 "question": "Your turn: how many times does this print \"hi\"?\n\n```python\nfor i in range(5):\n    print(\"hi\")\n```",
                 "answer": r"(^|[^\d.])5(?!\.?\d)|\bfive\b",
                 "right": "Right, 5 times. `range(5)` gives 0, 1, 2, 3, 4, which is five numbers.",
                 "wrong": "It prints 5 times. `range(5)` gives 0, 1, 2, 3, 4. That's five numbers, so the loop body runs five times.",
                 "again": "**Another way: a playlist**\n\nA `for` loop is like pressing play on a playlist of 5 songs. Each song plays once, then the next. `range(5)` is a playlist of the numbers 0 to 4, and the loop \"plays\" its body once for each one."},
                {"teach": "**Part 3: Repeating with while**\n\nSometimes you don't know how many times to repeat. You *keep stirring while the sugar hasn't dissolved*. That's a `while` loop: it repeats **as long as** a condition is `True`.\n\n```python\ncountdown = 3\nwhile countdown > 0:\n    print(countdown)\n    countdown = countdown - 1\nprint(\"Go!\")\n```\n\nThis prints 3, 2, 1, then Go!\n\nEach time round, Python checks the condition again. When `countdown` reaches 0, `countdown > 0` is `False` and the loop stops.\n\nBe careful: if nothing inside the loop changes the condition, it never stops. That's called an **infinite loop**.",
                 "question": "Your turn: in the countdown example, what's the last number printed before \"Go!\"?",
                 "answer": r"(^|[^\d.])1(?!\.?\d)|\bone\b",
                 "right": "Correct, `1`. After printing 1, countdown becomes 0 and the loop stops.",
                 "wrong": "It's `1`. The loop prints 3, 2, 1. After printing 1, countdown becomes 0, the check `0 > 0` is False, and the loop ends before printing 0.",
                 "again": "**Another way: a bus that keeps stopping**\n\nA `while` loop is a bus that asks one question at every stop: \"Are there still passengers?\" If yes, it drives on. When the answer is no, it stops for good. Something on board has to change, people getting off, or it would drive forever."},
            ],
            "some_experience": [
                {"teach": "**Part 1: if, elif, else**\n\n```python\nscore = 85\nif score >= 80:\n    grade = \"A\"\nelif score >= 50:\n    grade = \"Pass\"\nelse:\n    grade = \"Fail\"\n```\n\n- Blocks are defined by **indentation**, not braces. A wrong indent is a real error, not just style.\n- Conditions are checked **top to bottom**, and only the **first** true branch runs.\n- So order matters: put the most specific condition first.\n\nAny value works as a condition. Empty things (`0`, `\"\"`, `[]`, `None`) count as False, so `if name:` means \"if name isn't empty\".",
                 "question": "Your turn: what does this print?\n\n```python\nscore = 85\nif score >= 50:\n    print(\"pass\")\nelif score >= 80:\n    print(\"merit\")\n```",
                 "answer": r"^(?!.*\bmerit\b).*\bpass\b",
                 "right": "Right, `pass`. The first condition is already true, so `elif` is never checked.",
                 "wrong": "It prints `pass`. Python stops at the first true condition. 85 >= 50 is true, so `merit` is never reached. To fix it, check `>= 80` first.",
                 "again": "**Another angle: a queue at a counter**\n\nThe conditions stand in a queue. The value goes to the first one, then the next, and the first condition that says yes takes it. Nobody further back is even asked. So a wide condition like `>= 50` placed first catches 85 before the narrower `>= 80` ever gets a chance."},
                {"teach": "**Part 2: for loops**\n\n`for` loops over any sequence: a `range`, a string, a list.\n\n```python\nfor ch in \"hey\":\n    print(ch)          # h, e, y\n\nfor n in range(2, 10, 3):\n    print(n)           # 2, 5, 8\n```\n\n`range(start, stop, step)` stops **before** `stop`, which is the source of most off-by-one errors.\n\nTwo controls:\n\n- `break` leaves the loop straight away\n- `continue` skips the rest of this round and goes to the next\n\n```python\nfor n in range(1, 6):\n    if n == 3:\n        continue\n    print(n)           # 1, 2, 4, 5\n```",
                 "question": "Your turn: which numbers does `range(1, 10, 4)` give?",
                 "answer": r"(?=.*(^|[^\d.])1(?!\.?\d))(?=.*(^|[^\d.])5(?!\.?\d))(?=.*(^|[^\d.])9(?!\.?\d))",
                 "right": "Correct: 1, 5, 9. It starts at 1, adds 4 each time, and stops before 10.",
                 "wrong": "It gives 1, 5 and 9. Start at 1, then add the step of 4 each time: 5, 9. The next would be 13, which is past the stop of 10.",
                 "again": "**Another angle: write it out**\n\nFor `range(start, stop, step)`, write the start, keep adding the step, and cross out anything that reaches or passes the stop. Doing this on paper a few times makes off-by-one errors much easier to spot."},
                {"teach": "**Part 3: while loops**\n\n`while` repeats as long as its condition is true. Use it when you don't know the number of rounds in advance:\n\n```python\nattempts = 0\npassword = \"\"\nwhile password != \"open\" and attempts < 3:\n    password = input(\"Password: \")\n    attempts += 1\n```\n\nMake sure something in the body moves the condition towards `False`, or you get an infinite loop.\n\nA common pattern is `while True` with a `break`:\n\n```python\nwhile True:\n    cmd = input(\"> \")\n    if cmd == \"quit\":\n        break\n```",
                 "question": "Your turn: what does this print?\n\n```python\nn = 10\ncount = 0\nwhile n > 1:\n    n = n // 2\n    count += 1\nprint(count)\n```",
                 "answer": r"(^|[^\d.])3(?!\.?\d)|\bthree\b",
                 "right": "Correct, `3`. n goes 10, 5, 2, 1, so the loop runs three times.",
                 "wrong": "It prints `3`. Trace it: n goes from 10 to 5, then 2, then 1. That's three rounds. Then `1 > 1` is False and the loop stops.",
                 "again": "**Another angle: trace table**\n\nMake a small table with a column for each variable, and fill in one row per round of the loop. Check the condition before each row. It's the most reliable way to predict what a `while` loop does."},
            ],
        },
        "faq": [
            [["difference", "for and while", "while and for"], "Use `for` when you know what you're looping over (a list, a string, or `range(n)`). Use `while` when you repeat until something changes and you don't know how many rounds it will take."],
            [["elif"], "`elif` means \"else if\". Python checks each condition from top to bottom and runs only the first one that is true. `else` runs if none of them were."],
            [["indent", "space", "tab"], "Indentation (usually 4 spaces) shows which lines belong to the `if`, `for` or `while`. Lines indented by the same amount are in the same block."],
            [["range"], "`range(3)` gives 0, 1, 2. It starts at 0 and stops *before* the number you give. `range(1, 4)` gives 1, 2, 3."],
            [["break", "continue", "stop"], "`break` exits the loop straight away. `continue` skips the rest of this round and moves on to the next one."],
            [["while", "infinite", "forever"], "A `while` loop repeats as long as its condition is true. If nothing inside the loop changes the condition, it never stops. That's called an infinite loop."],
            [["else"], "`else` is the \"otherwise\" branch: it runs only when the `if` condition (and any `elif`) was false."],
        ],
        "summary": "That's the whole lesson! Key ideas: `if`, `elif` and `else` choose which block runs, `for` repeats over a sequence such as `range(n)`, and `while` repeats as long as a condition stays true.",
        "checks": [
            {
                "question": "Quick check: what does this print?\n\n```python\nx = 4\nif x > 5:\n    print(\"big\")\nelse:\n    print(\"small\")\n```",
                "answer": r"^(?!.*\bbig\b).*\bsmall\b",
                "right": "Correct, `small`. `4 > 5` is `False`, so Python skips the `if` block and runs the `else` block.",
                "wrong": "It prints `small`. Python checks `x > 5` first. Since 4 is not bigger than 5, the condition is `False`, so the `if` block is skipped and the `else` block runs instead. Only one of the two blocks ever runs.",
            },
            {
                "question": "Quick check: how many times does this print \"hi\"?\n\n```python\nfor i in range(4):\n    print(\"hi\")\n```",
                "answer": r"(^|[^\d.])4(?!\.?\d)|\bfour\b",
                "right": "Yes, 4 times. `range(4)` gives 0, 1, 2, 3, which is four values.",
                "wrong": "It prints 4 times. `range(4)` gives the numbers 0, 1, 2, 3. It starts at 0 and stops before 4, so there are four values, and the loop body runs once for each.",
            },
            {
                "question": "Quick check: what is the last number this prints?\n\n```python\nn = 1\nwhile n < 4:\n    print(n)\n    n = n + 1\n```",
                "answer": r"(^|[^\d.])3(?!\.?\d)|\bthree\b",
                "right": "Correct, `3`. After printing 3, `n` becomes 4, and `4 < 4` is `False`, so the loop stops.",
                "wrong": "The last number is `3`. Trace it: it prints 1, 2, 3, adding 1 each time. When `n` becomes 4, the check `n < 4` is `False`, so the loop stops before printing 4.",
            },
            {
                "question": "Quick check: what does this print?\n\n```python\ntotal = 0\nfor i in range(1, 4):\n    total = total + i\nprint(total)\n```",
                "answer": r"(^|[^\d.])6(?!\.?\d)|\bsix\b",
                "right": "Yes, `6`. The loop adds 1, then 2, then 3: 1 + 2 + 3 = 6.",
                "wrong": "It prints `6`. `range(1, 4)` gives 1, 2, 3, and each round adds one of them to `total`: 0 + 1 = 1, 1 + 2 = 3, 3 + 3 = 6.",
            },
        ],
    },
    # ------------------------------------------------------------------
    # FYP2, Sprint 5.
    "functions": {
        "diagnostic": [
            EXPERIENCE_QUESTION,
            {"new": "Think of something you make again and again, like a cup of tea. If you wrote the recipe down once, what would you need to give it each time, and what would you get at the end?",
             "experienced": "What do you think this prints?\n\n```python\ndef double(n):\n    return n * 2\n\nprint(double(4))\n```"},
            {"new": "If you write a note on the whiteboard in one classroom, can someone in a different classroom read it? Why or why not?",
             "experienced": "What do you think this prints?\n\n```python\nx = 5\n\ndef change():\n    x = 10\n\nchange()\nprint(x)\n```"},
        ],
        "classify": [
            {"pattern": r"\b(ingredient\w*|input\w*|water|tea|milk|sugar|cup|cups|drink|result|output|give|gives|get|gets|return\w*)\b|(^|[^\d.])8(?!\.?\d)|\beight\b",
             "gap": "what a function takes in and gives back"},
            {"pattern": r"\b(no|not|can'?t|cannot|only|inside|local|scope|separate)\b|(^|[^\d.])5(?!\.?\d)|\bfive\b",
             "gap": "how variable scope works"},
        ],
        "parts": {
            "beginner": [
                {"teach": "**Part 1: A function is a saved recipe**\n\nWhen you make tea, you don't work out the steps from scratch every time. You follow the same recipe. A **function** is a recipe you write once, give a name, and then use whenever you need it.\n\n```python\ndef greet():\n    print(\"Hello!\")\n    print(\"Welcome back.\")\n\ngreet()\ngreet()\n```\n\n- `def` starts the recipe and gives it a name, here `greet`.\n- The indented lines are the steps.\n- Writing the recipe does nothing yet. `greet()` **calls** it, which runs the steps.\n\nThis code calls `greet()` twice, so both lines are printed twice.",
                 "question": "Your turn: how many times does this print \"Hi\"?\n\n```python\ndef say_hi():\n    print(\"Hi\")\n\nsay_hi()\nsay_hi()\nsay_hi()\n```",
                 "answer": r"(^|[^\d.])3(?!\.?\d)|\bthree\b",
                 "right": "Right, 3 times. The function is defined once, and each of the three calls runs it again.",
                 "wrong": "It prints \"Hi\" 3 times. Defining the function with `def` prints nothing. Each call, `say_hi()`, runs it once, and there are three calls.",
                 "again": "**Another way: a button on a microwave**\n\nA microwave has a \"popcorn\" button. Someone set up its steps once: the power and the time. Now you press the button whenever you want popcorn. `def` is setting up the button, and `say_hi()` is pressing it. Setting it up does nothing on its own; each press runs it."},
                {"teach": "**Part 2: Handing values in and getting one back**\n\nA shopping app adds the same delivery fee to every order. The rule never changes, but the order price does. A function can take that price in and hand the new total back:\n\n```python\ndef add_delivery(price):\n    return price + 5\n\ntotal = add_delivery(20)\nprint(total)   # 25\n```\n\n- `price` is a **parameter**: a name for the value you hand in. Calling `add_delivery(20)` puts 20 into `price`.\n- `return` hands a value back to the place where the function was called. Here, 25 goes into `total`.\n\n`print` only shows a value on the screen. `return` gives the value back, so the rest of your program can keep using it.",
                 "question": "Your turn: what does this print?\n\n```python\ndef add_delivery(price):\n    return price + 5\n\nprint(add_delivery(12))\n```",
                 "answer": r"(^|[^\d.])17(?!\.?\d)|\bseventeen\b",
                 "right": "Exactly, `17`. 12 goes into `price`, the function returns 12 + 5, and `print` shows it.",
                 "wrong": "It prints `17`. Calling `add_delivery(12)` puts 12 into `price`. The function returns 12 + 5, which is 17, and `print` shows that value.",
                 "again": "**Another way: a vending machine**\n\nYou put money in (the parameter), the machine does its job inside, and a drink drops out (the return value). You don't need to see what happens inside; you just use what comes out. `add_delivery(12)` is putting 12 in, and 17 is what drops out."},
                {"teach": "**Part 3: What happens inside stays inside**\n\nA note on the whiteboard in one classroom can only be read in that room. Variables created inside a function are the same: they are **local**, and they disappear when the function finishes.\n\n```python\ndef make_tea():\n    cups = 2\n    print(\"Making\", cups, \"cups\")\n\nmake_tea()\nprint(cups)   # NameError: name 'cups' is not defined\n```\n\n- `cups` only exists while `make_tea()` is running.\n- A variable created outside every function is **global**: any part of the program can read it.\n\nTo get a value out of a function, `return` it instead of trying to reach inside.",
                 "question": "Your turn: can the last line of this code print `secret`? Answer yes or no, and say why.\n\n```python\ndef hide():\n    secret = 42\n\nhide()\nprint(secret)\n```",
                 "answer": r"^(?!\s*yes\b).*\b(no|not|can'?t|cannot|error|nameerror|local|inside|only)\b",
                 "right": "Correct, it can't. `secret` is local to `hide()`, so it no longer exists when the last line runs, and Python raises a NameError.",
                 "wrong": "It can't. `secret` is created inside `hide()`, so it is local to that function and disappears when the function ends. The last line raises a NameError. To use the value outside, the function would need to `return secret`.",
                 "again": "**Another way: a hotel room safe**\n\nWhatever you put in your room's safe stays in that room, and when you check out the room is cleared. A function's local variables are like the safe: they exist while the function runs and are gone when it ends. If you want to keep something, you take it with you, which in Python means `return` it."},
            ],
            "some_experience": [
                {"teach": "**Part 1: def, calls and default arguments**\n\n```python\ndef greet(name, greeting=\"Hello\"):\n    return greeting + \", \" + name + \"!\"\n\nprint(greet(\"Aina\"))                       # Hello, Aina!\nprint(greet(\"Ben\", \"Hi\"))                  # Hi, Ben!\nprint(greet(greeting=\"Hey\", name=\"Dan\"))    # Hey, Dan!\n```\n\n- `def` only builds the function. It runs when it is **called**.\n- `greeting=\"Hello\"` is a **default**: the caller may leave it out.\n- Arguments can be passed by position or by name. Keyword arguments can come in any order, but they must come after positional ones.\n\nFunctions are values too: `say = greet` gives the same function a second name.",
                 "question": "Your turn: what does this print?\n\n```python\ndef power(base, exp=2):\n    return base ** exp\n\nprint(power(3) + power(2, 3))\n```",
                 "answer": r"(^|[^\d.])17(?!\.?\d)|\bseventeen\b",
                 "right": "Correct, `17`. `power(3)` uses the default `exp=2`, giving 9, and `power(2, 3)` gives 8.",
                 "wrong": "It prints `17`. `power(3)` leaves out `exp`, so the default 2 is used: 3 ** 2 = 9. `power(2, 3)` gives 2 ** 3 = 8. Together that's 17.",
                 "again": "**Another angle: fill in the form**\n\nThink of each call as filling in a form whose fields are the parameters. Positional arguments fill the fields from left to right, keyword arguments name the field directly, and any field left empty uses its default. Write the filled-in form out for each call, then work out the result."},
                {"teach": "**Part 2: return versus print, and returning several values**\n\n```python\ndef area(w, h):\n    print(w * h)          # shows it, but returns None\n\ndef area2(w, h):\n    return w * h\n\nx = area(2, 3)            # prints 6\nprint(x)                  # None\nprint(area2(2, 3) + 1)    # 7\n```\n\n- A function without `return` (or with a bare `return`) gives back `None`.\n- `return` ends the function straight away; lines after it don't run.\n- To return several values, return a tuple and unpack it:\n\n```python\ndef min_max(nums):\n    return min(nums), max(nums)\n\nlow, high = min_max([4, 9, 1])   # 1 and 9\n```",
                 "question": "Your turn: what does this print?\n\n```python\ndef check(n):\n    if n > 0:\n        return \"positive\"\n    print(\"not positive\")\n\nresult = check(-1)\nprint(result)\n```",
                 "answer": r"\bnone\b",
                 "right": "Right: it prints `not positive`, then `None`. The `if` is false, so the function reaches its end without a `return` and gives back `None`.",
                 "wrong": "It prints `not positive` and then `None`. For -1 the `if` is false, so the `return` never runs. The function prints its message and ends without returning anything, so `result` is `None`.",
                 "again": "**Another angle: a courier**\n\n`print` is shouting the answer across the room: everyone hears it, but nobody can hold on to it. `return` is a courier handing the answer to whoever called. If the function finishes without handing anything over, the caller receives an empty parcel: `None`."},
                {"teach": "**Part 3: Local, global and the LEGB rule**\n\nPython looks a name up in this order: **L**ocal, **E**nclosing function, **G**lobal, **B**uilt-in.\n\n```python\ncount = 0\n\ndef bump():\n    count = count + 1\n\nbump()                    # UnboundLocalError\n```\n\nAssigning to `count` anywhere inside `bump` makes `count` local to the whole function, so reading it on the right-hand side fails. Two fixes:\n\n```python\ndef bump():\n    global count\n    count = count + 1\n\ndef bumped(c):            # usually better: no hidden state\n    return c + 1\n\ncount = bumped(count)\n```\n\nReading a global inside a function is fine; only assigning to it needs `global`. Passing values in and returning results makes functions easier to test.",
                 "question": "Your turn: what does this print?\n\n```python\nx = 1\n\ndef f():\n    x = 2\n    return x\n\nprint(f(), x)\n```",
                 "answer": r"(^|[^\d.])2(?!\.?\d)\D*(^|[^\d.])1(?!\.?\d)",
                 "right": "Correct: `2 1`. The `x = 2` inside `f` creates a new local `x`; the global `x` stays 1.",
                 "wrong": "It prints `2 1`. Inside `f`, `x = 2` creates a local variable that only exists in the function, so `f()` returns 2. The global `x` is untouched and is still 1.",
                 "again": "**Another angle: name tags in different rooms**\n\nInside a function, writing `x = ...` puts a new name tag on a value in that room only. Python checks the nearest room first: local, then any enclosing function, then the global hall, then the built-ins. So the `x` inside `f` and the `x` outside are two different tags that happen to share a name."},
            ],
        },
        "faq": [
            [["parameter", "argument"], "A **parameter** is the name in the `def` line, like `price` in `def add_delivery(price):`. An **argument** is the actual value you pass in when you call it, like `20` in `add_delivery(20)`."],
            [["return", "print"], "`print` shows a value on the screen. `return` hands the value back to the code that called the function, so it can be stored or used in a calculation. A function without `return` gives back `None`."],
            [["none"], "`None` is Python's \"nothing\" value. A function that ends without a `return` gives back `None`."],
            [["global"], "A global variable is created outside every function, so any part of the program can read it. To change it from inside a function you have to write `global name` first, but it's usually clearer to pass the value in and return the new one."],
            [["local", "scope"], "**Scope** is where a name can be used. Variables created inside a function are local: they exist only while the function runs and can't be seen outside it."],
            [["why", "point of"], "Functions let you write a set of steps once and reuse them, give those steps a clear name, and change them in one place instead of in every copy."],
            [["def", "define", "call"], "`def name():` defines a function: it saves the steps but doesn't run them. Writing `name()` calls it, which runs the steps."],
        ],
        "summary": "That's the whole lesson! Key ideas: `def` saves a function and a call runs it, parameters bring values in and `return` hands a result back, and variables created inside a function are local to it.",
        "checks": [
            {
                "question": "Quick check: what does this print?\n\n```python\ndef triple(n):\n    return n * 3\n\nprint(triple(5))\n```",
                "answer": r"(^|[^\d.])15(?!\.?\d)|\bfifteen\b",
                "right": "Correct, `15`. 5 goes into `n`, and the function returns 5 * 3.",
                "wrong": "It prints `15`. Calling `triple(5)` puts 5 into the parameter `n`. The function returns 5 * 3, which is 15, and `print` shows it.",
            },
            {
                "question": "Quick check: how many times does this print \"Ready\"?\n\n```python\ndef ready():\n    print(\"Ready\")\n\nready()\nready()\n```",
                "answer": r"(^|[^\d.])2(?!\.?\d)|\btwo\b|\btwice\b",
                "right": "Yes, twice. Defining `ready` prints nothing; each of the two calls runs it once.",
                "wrong": "It prints \"Ready\" 2 times. The `def` part only saves the function. It runs each time it is called, and `ready()` is called twice.",
            },
            {
                "question": "Quick check: what does this print?\n\n```python\nlevel = 1\n\ndef start():\n    level = 5\n\nstart()\nprint(level)\n```",
                "answer": r"^(?!.*(^|[^\d.])5(?!\.?\d)).*((^|[^\d.])1(?!\.?\d)|\bone\b)",
                "right": "Correct, `1`. The `level = 5` inside `start` makes a local variable; the global `level` is still 1.",
                "wrong": "It prints `1`. The `level = 5` inside `start()` creates a new local variable that only exists inside the function. The `level` outside was never changed, so it is still 1.",
            },
            {
                "question": "Quick check: what does this print?\n\n```python\ndef add(a, b):\n    return a + b\n\nprint(add(2, 3) + 1)\n```",
                "answer": r"(^|[^\d.])6(?!\.?\d)|\bsix\b",
                "right": "Yes, `6`. `add(2, 3)` returns 5, and adding 1 gives 6.",
                "wrong": "It prints `6`. `add(2, 3)` puts 2 into `a` and 3 into `b` and returns 5. That returned value is then used in `5 + 1`, which is 6.",
            },
        ],
    },
}
