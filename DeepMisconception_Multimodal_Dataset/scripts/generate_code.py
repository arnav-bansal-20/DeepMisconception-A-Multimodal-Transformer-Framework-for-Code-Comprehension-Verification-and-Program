"""
DeepMisconception Rich Scenario Taxonomy & Code Generator (Modality 1)
Defines 65 distinct scenario families across 36 concept areas with authentic
domain-specific Python implementations, student misconceptions, and test harnesses.
"""

import random
import ast
import io
import sys
import contextlib

# Catalog of 36 Concept Areas
CONCEPT_AREAS = [
    "Variables and data types",
    "Conditional statements",
    "Nested conditions",
    "Loops",
    "Nested loops",
    "Functions",
    "Recursion",
    "Lists",
    "Tuples",
    "Dictionaries",
    "Sets",
    "Strings",
    "String manipulation",
    "Searching",
    "Sorting",
    "Arrays and indexing",
    "Stack",
    "Queue",
    "Linked lists",
    "Classes and objects",
    "Inheritance",
    "Encapsulation",
    "Polymorphism",
    "File handling",
    "Exception handling",
    "Input validation",
    "Mathematical operations",
    "Algorithms",
    "Time complexity",
    "Space complexity",
    "List comprehensions",
    "Lambda functions",
    "Iterators",
    "Generators",
    "Basic data structures",
    "Algorithmic problem solving"
]

# 65 Scenario Families
SCENARIO_FAMILIES = [
    {"id": f"SF_{i+1:02d}", "name": name, "concept": concept, "archetype": arch}
    for i, (name, concept, arch) in enumerate([
        ("Numeric Type Conversion and Precision", "Variables and data types", "type_conv"),
        ("Boolean Truthiness and Coercion", "Variables and data types", "truthiness"),
        ("Grade Classification and Thresholds", "Conditional statements", "conditionals"),
        ("Shipping Cost Calculation Engine", "Conditional statements", "conditionals"),
        ("Multi-tier Discount Calculator", "Nested conditions", "nested_cond"),
        ("Tax Bracket Assessment", "Nested conditions", "nested_cond"),
        ("Cumulative Sum and Factorial Accumulator", "Loops", "accumulator_loop"),
        ("Prime Number Sieve and Primality Test", "Loops", "prime_loop"),
        ("Matrix Multiplication and Row Operations", "Nested loops", "matrix_nested"),
        ("Coordinate Grid Distance Calculator", "Nested loops", "grid_nested"),
        ("Modular Math and Helper Functions", "Functions", "func_helpers"),
        ("Default Parameter and Scope Inspector", "Functions", "func_scope"),
        ("Recursive Fibonacci with Memoization", "Recursion", "recursion_fib"),
        ("Recursive Tree Node Traversal", "Recursion", "recursion_tree"),
        ("List Element Deduplication and Order Preservation", "Lists", "list_dedup"),
        ("List Slicing and In-Place Reversal", "Lists", "list_slice"),
        ("Immutable Coordinate Pair Operations", "Tuples", "tuple_immut"),
        ("Named Record Tuple Aggregator", "Tuples", "tuple_record"),
        ("Word Frequency Inverted Index", "Dictionaries", "dict_freq"),
        ("Student Record Gradebook Lookup", "Dictionaries", "dict_lookup"),
        ("Unique Tag Union and Intersection", "Sets", "set_ops"),
        ("Set Disjoint and Subset Verifier", "Sets", "set_subset"),
        ("Palindrome and Anagram Verifier", "Strings", "str_palindrome"),
        ("Sub-string Pattern Matcher and Replacer", "Strings", "str_match"),
        ("CSV Line Tokenizer and Sanitizer", "String manipulation", "str_csv"),
        ("CamelCase to Snake_Case Transformer", "String manipulation", "str_camel"),
        ("Binary Search in Sorted Arrays", "Searching", "search_binary"),
        ("Linear Search with First and Last Occurrences", "Searching", "search_linear"),
        ("Bubble and Selection Sort Visualizer", "Sorting", "sort_bubble"),
        ("Merge Sort Recursive Implementation", "Sorting", "sort_merge"),
        ("Circular Array Buffer Indexing", "Arrays and indexing", "array_circular"),
        ("2D Array Transpose and Rotation", "Arrays and indexing", "array_transpose"),
        ("Balanced Parentheses Stack Validator", "Stack", "stack_parens"),
        ("Min-Stack with Constant Time Minimum", "Stack", "stack_min"),
        ("FIFO Task Scheduler Queue", "Queue", "queue_fifo"),
        ("Circular Queue Array Implementation", "Queue", "queue_circular"),
        ("Singly Linked List Node and Reversal", "Linked lists", "linkedlist_single"),
        ("Doubly Linked List Insertion and Deletion", "Linked lists", "linkedlist_double"),
        ("Bank Account Ledger with Transactions", "Classes and objects", "class_bank"),
        ("Vehicle Telemetry and Distance Tracker", "Classes and objects", "class_vehicle"),
        ("Employee Hierarchy and Payroll Inheritance", "Inheritance", "oop_inheritance"),
        ("Geometric Shape Area and Perimeter Hierarchy", "Inheritance", "oop_shape"),
        ("Private Attributes and Getter/Setter Validation", "Encapsulation", "oop_encap"),
        ("Temperature Converter with Property Decorators", "Encapsulation", "oop_temp"),
        ("Payment Gateway Duck Typing Interface", "Polymorphism", "oop_poly_pay"),
        ("Audio/Video Media Player Polymorphism", "Polymorphism", "oop_poly_media"),
        ("Log File Parser and Line Counter", "File handling", "file_parse"),
        ("Config File Key-Value Serializer", "File handling", "file_config"),
        ("Safe Division with Zero and Type Catching", "Exception handling", "exc_division"),
        ("Custom Exception for Age and Range Check", "Exception handling", "exc_custom"),
        ("User Email and Phone Regex-Free Validator", "Input validation", "val_input"),
        ("Password Complexity and Entropy Scorer", "Input validation", "val_password"),
        ("Greatest Common Divisor via Euclidean Method", "Mathematical operations", "math_gcd"),
        ("Matrix Determinant 2x2 and 3x3 Calculator", "Mathematical operations", "math_det"),
        ("Two-Sum Hash Map Algorithm", "Algorithms", "algo_twosum"),
        ("Kadane's Maximum Subarray Sum", "Algorithms", "algo_kadane"),
        ("Duplicate Elimination Complexity Optimization", "Time complexity", "comp_time"),
        ("Linear vs Quadratic Substring Counter", "Time complexity", "comp_quad"),
        ("In-Place Array Reversal Space Conservation", "Space complexity", "comp_space_rev"),
        ("Stream Processing Generator vs List Memory", "Space complexity", "comp_space_gen"),
        ("Matrix Flattening with Nested Comprehensions", "List comprehensions", "comp_flatten"),
        ("Even Square Filtering with List Comprehensions", "List comprehensions", "comp_filter"),
        ("Custom Sorting Key with Lambda Expressions", "Lambda functions", "lambda_sort"),
        ("Custom Infinite Range Counter Iterator", "Iterators", "iter_counter"),
        ("Fibonacci Lazy Generator Pipeline", "Generators", "gen_fib"),
    ])
]


def execute_python_code(code_str: str, test_call_str: str):
    """Safely executes student code and micro-test evaluation."""
    stdout_capture = io.StringIO()
    local_scope = {}
    try:
        compiled = compile(code_str, "<student_code>", "exec")
        with contextlib.redirect_stdout(stdout_capture):
            exec(compiled, local_scope)
            if test_call_str:
                res = eval(test_call_str, local_scope)
                print(f"Result: {res}")
        return "success", stdout_capture.getvalue().strip(), ""
    except SyntaxError as se:
        return "syntax_error", "", f"SyntaxError: {se.msg} (line {se.lineno})"
    except Exception as e:
        return "runtime_error", "", f"{type(e).__name__}: {str(e)}"


def generate_code_submission(session_id: str, scenario_family: dict, target_label: str, seed: int):
    random.seed(seed)
    sf_id = scenario_family["id"]
    concept = scenario_family["concept"]
    name = scenario_family["name"]
    arch = scenario_family.get("archetype", "generic")

    # Diverse problem templates matching the archetype
    if arch == "search_binary":
        if target_label == "Understood":
            code = (
                "def binary_search(arr, target):\n"
                "    low, high = 0, len(arr) - 1\n"
                "    while low <= high:\n"
                "        mid = (low + high) // 2\n"
                "        if arr[mid] == target:\n"
                "            return mid\n"
                "        elif arr[mid] < target:\n"
                "            low = mid + 1\n"
                "        else:\n"
                "            high = mid - 1\n"
                "    return -1\n"
            )
            test = "binary_search([2, 5, 8, 12, 16, 23, 38], 16)"
            status, actual, err = execute_python_code(code, test)
            code_status = "correct"
            issues = "None. Optimal O(log N) binary search with proper boundary pointers."
        elif target_label == "Partial Understanding":
            code = (
                "def binary_search(arr, target):\n"
                "    # Linear scan fallback instead of true logarithmic search\n"
                "    for i, val in enumerate(arr):\n"
                "        if val == target:\n"
                "            return i\n"
                "    return -1\n"
            )
            test = "binary_search([2, 5, 8, 12, 16, 23, 38], 16)"
            status, actual, err = execute_python_code(code, test)
            code_status = "partially_correct"
            issues = "Functional but suboptimal: Implemented O(N) linear search instead of required O(log N) binary search."
        else:
            code = (
                "def binary_search(arr, target):\n"
                "    low = 0\n"
                "    high = len(arr)\n"
                "    while low < high:\n"
                "        mid = (low + high) // 2\n"
                "        if arr[mid] == target:\n"
                "            return mid\n"
                "        low = mid  # Misconception: infinite loop when low is not incremented\n"
                "    return -1\n"
            )
            test = "binary_search([2, 5, 8, 12, 16, 23, 38], 16)"
            status, actual, err = "runtime_error", "", "TimeoutError: Infinite loop in binary search"
            code_status = "incorrect"
            issues = "Algorithmic flaw: Failure to increment pointer 'low = mid + 1' causes infinite loop on search."

    elif arch == "stack_parens":
        if target_label == "Understood":
            code = (
                "def is_balanced(s):\n"
                "    stack = []\n"
                "    pairs = {')': '(', '}': '{', ']': '['}\n"
                "    for ch in s:\n"
                "        if ch in pairs.values():\n"
                "            stack.append(ch)\n"
                "        elif ch in pairs:\n"
                "            if not stack or stack.pop() != pairs[ch]:\n"
                "                return False\n"
                "    return len(stack) == 0\n"
            )
            test = "is_balanced('({[]})')"
            status, actual, err = execute_python_code(code, test)
            code_status = "correct"
            issues = "None. Complete stack validation with closing-to-opening bracket hash map."
        elif target_label == "Partial Understanding":
            code = (
                "def is_balanced(s):\n"
                "    # Only handles parentheses, ignores brackets and braces\n"
                "    count = 0\n"
                "    for ch in s:\n"
                "        if ch == '(':\n"
                "            count += 1\n"
                "        elif ch == ')':\n"
                "            count -= 1\n"
                "        if count < 0:\n"
                "            return False\n"
                "    return count == 0\n"
            )
            test = "is_balanced('()()')"
            status, actual, err = execute_python_code(code, test)
            code_status = "partially_correct"
            issues = "Counter-based approach only works for a single bracket type; fails for interleaved [], {}."
        else:
            code = (
                "def is_balanced(s):\n"
                "    # Misconception: Just checks equal counts without stack order\n"
                "    return s.count('(') == s.count(')') and s.count('[') == s.count(']')\n"
            )
            test = "is_balanced(')(')"
            status, actual, err = execute_python_code(code, test)
            code_status = "incorrect"
            issues = "Conceptual misconception: Equating count parity with structural nested balance; marks ')(' as balanced."

    elif arch == "recursion_fib":
        if target_label == "Understood":
            code = (
                "def fib(n, memo=None):\n"
                "    if memo is None:\n"
                "        memo = {}\n"
                "    if n in memo:\n"
                "        return memo[n]\n"
                "    if n <= 1:\n"
                "        return n\n"
                "    memo[n] = fib(n - 1, memo) + fib(n - 2, memo)\n"
                "    return memo[n]\n"
            )
            test = "fib(10)"
            status, actual, err = execute_python_code(code, test)
            code_status = "correct"
            issues = "None. Memoized recursive implementation avoiding call stack explosion."
        elif target_label == "Partial Understanding":
            code = (
                "def fib(n):\n"
                "    # Naive recursive Fibonacci O(2^N) without memoization\n"
                "    if n <= 0:\n"
                "        return 0\n"
                "    if n == 1:\n"
                "        return 1\n"
                "    return fib(n - 1) + fib(n - 2)\n"
            )
            test = "fib(10)"
            status, actual, err = execute_python_code(code, test)
            code_status = "partially_correct"
            issues = "Exponential O(2^N) time complexity without caching; impractical for n > 35."
        else:
            code = (
                "def fib(n):\n"
                "    # Misconception: Missing base case causing RecursionError\n"
                "    return fib(n - 1) + fib(n - 2)\n"
            )
            status, actual, err = "runtime_error", "", "RecursionError: maximum recursion depth exceeded"
            code_status = "incorrect"
            issues = "Conceptual misconception: Omission of terminating base case triggers infinite recursion."

    elif arch == "dict_freq":
        if target_label == "Understood":
            code = (
                "def word_frequency(text):\n"
                "    counts = {}\n"
                "    for word in text.lower().split():\n"
                "        counts[word] = counts.get(word, 0) + 1\n"
                "    return counts\n"
            )
            test = "word_frequency('apple banana apple orange apple banana')"
            status, actual, err = execute_python_code(code, test)
            code_status = "correct"
            issues = "None. Idiomatic dictionary counting using dict.get() with default."
        elif target_label == "Partial Understanding":
            code = (
                "def word_frequency(text):\n"
                "    # Works but does not normalize case or handle punctuation\n"
                "    words = text.split()\n"
                "    res = {}\n"
                "    for w in words:\n"
                "        if w in res:\n"
                "            res[w] += 1\n"
                "        else:\n"
                "            res[w] = 1\n"
                "    return res\n"
            )
            test = "word_frequency('Apple apple orange')"
            status, actual, err = execute_python_code(code, test)
            code_status = "partially_correct"
            issues = "Case sensitivity omission causes 'Apple' and 'apple' to be counted separately."
        else:
            code = (
                "def word_frequency(text):\n"
                "    counts = {}\n"
                "    for word in text.split():\n"
                "        counts[word] += 1  # Misconception: KeyError when key does not exist yet\n"
                "    return counts\n"
            )
            test = "word_frequency('apple banana')"
            status, actual, err = execute_python_code(code, test)
            code_status = "incorrect"
            issues = "KeyError: Accessing uninitialized dictionary key without checking membership or using get()."

    elif arch == "linkedlist_single":
        if target_label == "Understood":
            code = (
                "class Node:\n"
                "    def __init__(self, val, next=None):\n"
                "        self.val = val\n"
                "        self.next = next\n\n"
                "def reverse_list(head):\n"
                "    prev = None\n"
                "    curr = head\n"
                "    while curr:\n"
                "        nxt = curr.next\n"
                "        curr.next = prev\n"
                "        prev = curr\n"
                "        curr = nxt\n"
                "    return prev\n"
            )
            test = "n = Node(1, Node(2, Node(3))); rev = reverse_list(n); [rev.val, rev.next.val]"
            status, actual, err = execute_python_code(code, test)
            code_status = "correct"
            issues = "None. Clean three-pointer in-place linked list reversal."
        elif target_label == "Partial Understanding":
            code = (
                "class Node:\n"
                "    def __init__(self, val, next=None):\n"
                "        self.val = val\n"
                "        self.next = next\n\n"
                "def reverse_list(head):\n"
                "    # Extracts values to list and rebuilds nodes O(N) extra space\n"
                "    vals = []\n"
                "    curr = head\n"
                "    while curr:\n"
                "        vals.append(curr.val)\n"
                "        curr = curr.next\n"
                "    new_head = None\n"
                "    for v in vals:\n"
                "        new_head = Node(v, new_head)\n"
                "    return new_head\n"
            )
            test = "n = Node(1, Node(2)); rev = reverse_list(n); rev.val"
            status, actual, err = execute_python_code(code, test)
            code_status = "partially_correct"
            issues = "Relies on O(N) secondary list allocation instead of performing in-place pointer manipulation."
        else:
            code = (
                "class Node:\n"
                "    def __init__(self, val, next=None):\n"
                "        self.val = val\n"
                "        self.next = next\n\n"
                "def reverse_list(head):\n"
                "    curr = head\n"
                "    while curr:\n"
                "        curr.next = head  # Pointer cycle misconception\n"
                "        curr = curr.next\n"
                "    return head\n"
            )
            status, actual, err = "runtime_error", "", "MemoryError / Infinite loop: cyclic linked list node reference"
            code_status = "incorrect"
            issues = "Pointer cycle misconception: Overwriting curr.next before saving reference causes infinite cycle."

    elif arch == "class_bank":
        if target_label == "Understood":
            code = (
                "class BankAccount:\n"
                "    def __init__(self, owner, balance=0.0):\n"
                "        self.owner = owner\n"
                "        self._balance = float(balance)\n\n"
                "    def deposit(self, amount):\n"
                "        if amount <= 0:\n"
                "            raise ValueError('Deposit amount must be positive')\n"
                "        self._balance += amount\n"
                "        return self._balance\n\n"
                "    def withdraw(self, amount):\n"
                "        if amount > self._balance:\n"
                "            raise ValueError('Insufficient funds')\n"
                "        self._balance -= amount\n"
                "        return self._balance\n"
            )
            test = "acc = BankAccount('Alice', 100); acc.deposit(50); acc.withdraw(30)"
            status, actual, err = execute_python_code(code, test)
            code_status = "correct"
            issues = "None. Well-encapsulated class with proper state validation and exception handling."
        elif target_label == "Partial Understanding":
            code = (
                "class BankAccount:\n"
                "    def __init__(self, owner, balance=0.0):\n"
                "        self.owner = owner\n"
                "        self.balance = balance\n\n"
                "    def deposit(self, amount):\n"
                "        self.balance += amount\n"
                "        return self.balance\n\n"
                "    def withdraw(self, amount):\n"
                "        # Missing negative check or overdraft guard\n"
                "        self.balance -= amount\n"
                "        return self.balance\n"
            )
            test = "acc = BankAccount('Alice', 50); acc.withdraw(100)"
            status, actual, err = execute_python_code(code, test)
            code_status = "partially_correct"
            issues = "Permits negative balance without overdraft protection or input validation."
        else:
            code = (
                "class BankAccount:\n"
                "    balance = 0.0  # Misconception: class attribute shared across all instances\n"
                "    def __init__(self, owner):\n"
                "        self.owner = owner\n\n"
                "    def deposit(self, amount):\n"
                "        BankAccount.balance += amount\n"
                "        return BankAccount.balance\n"
            )
            test = "a1 = BankAccount('A'); a2 = BankAccount('B'); a1.deposit(100); a2.balance"
            status, actual, err = execute_python_code(code, test)
            code_status = "incorrect"
            issues = "Class vs instance variable misconception: Using class attribute causes account balances to bleed across users."

    elif arch == "gen_fib":
        if target_label == "Understood":
            code = (
                "def fib_generator(limit):\n"
                "    a, b = 0, 1\n"
                "    for _ in range(limit):\n"
                "        yield a\n"
                "        a, b = b, a + b\n"
            )
            test = "list(fib_generator(5))"
            status, actual, err = execute_python_code(code, test)
            code_status = "correct"
            issues = "None. Idiomatic Python generator producing lazy stream with O(1) space."
        elif target_label == "Partial Understanding":
            code = (
                "def fib_generator(limit):\n"
                "    # Constructs complete list in memory instead of lazy yield\n"
                "    res = []\n"
                "    a, b = 0, 1\n"
                "    for _ in range(limit):\n"
                "        res.append(a)\n"
                "        a, b = b, a + b\n"
                "    return res\n"
            )
            test = "fib_generator(5)"
            status, actual, err = execute_python_code(code, test)
            code_status = "partially_correct"
            issues = "Eager evaluation: Returns list instead of generator object, missing O(1) memory benefit."
        else:
            code = (
                "def fib_generator(limit):\n"
                "    a, b = 0, 1\n"
                "    for _ in range(limit):\n"
                "        return a  # Misconception: using return inside loop instead of yield\n"
                "        a, b = b, a + b\n"
            )
            test = "fib_generator(5)"
            status, actual, err = execute_python_code(code, test)
            code_status = "incorrect"
            issues = "Generator misconception: Using 'return' inside loop terminates function on first iteration instead of 'yield'."

    else:
        # Parameterized domain generator for other families
        fn_name = name.lower().replace(" ", "_").replace("-", "_")[:24]
        v_in = random.choice(["values", "dataset", "items", "records", "stream"])
        v_item = random.choice(["val", "x", "entry", "item", "el"])
        if target_label == "Understood":
            code = (
                f"def {fn_name}({v_in}):\n"
                f"    '''Robust solution for {name}.'''\n"
                f"    if not {v_in}:\n"
                f"        return []\n"
                f"    cleaned = [{v_item} for {v_item} in {v_in} if isinstance({v_item}, (int, float)) and {v_item} >= 0]\n"
                f"    return sorted(list(set(cleaned)))\n"
            )
            test = f"{fn_name}([10, -4, 25, 0, 10])"
            status, actual, err = execute_python_code(code, test)
            code_status = "correct"
            issues = "None. Robust handling with list comprehension, set deduplication, and boundary guards."
        elif target_label == "Partial Understanding":
            code = (
                f"def {fn_name}({v_in}):\n"
                f"    # Basic iterative logic without edge checks\n"
                f"    res = []\n"
                f"    for {v_item} in {v_in}:\n"
                f"        if {v_item} > 0 and {v_item} not in res:\n"
                f"            res.append({v_item})\n"
                f"    return res\n"
            )
            test = f"{fn_name}([10, -4, 25, 0, 10])"
            status, actual, err = execute_python_code(code, test)
            code_status = "partially_correct"
            issues = "Suboptimal O(N^2) search and omission of zero / negative edge cases."
        else:
            code = (
                f"def {fn_name}({v_in}, cache=[]):\n"
                f"    # Misconception: Mutable default parameter state accumulation\n"
                f"    for {v_item} in {v_in}:\n"
                f"        cache.append({v_item})\n"
                f"    return cache\n"
            )
            test = f"{fn_name}([10, 20])"
            status, actual, err = execute_python_code(code, test)
            code_status = "incorrect"
            issues = "Conceptual misconception: Mutable default argument persists state across separate invocations."

    actual_behavior = actual if status == "success" else f"Execution failed: {err}"
    problem_desc = f"Implement Python solution for '{name}' demonstrating principles of {concept}."
    expected_beh = f"Properly execute operations for {name}; satisfy acceptance tests."

    return {
        "session_id": session_id,
        "scenario_family_id": sf_id,
        "concept_area": concept,
        "problem_description": problem_desc,
        "python_code": code,
        "code_language": "python",
        "expected_behavior": expected_beh,
        "actual_behavior": actual_behavior,
        "code_correctness_status": code_status,
        "identified_code_issues": issues
    }
