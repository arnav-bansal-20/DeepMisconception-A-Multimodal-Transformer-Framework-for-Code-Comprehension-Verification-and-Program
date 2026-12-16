"""
DeepMisconception Viva Q&A Generation Engine (Modality 2)
Generates 3-5 code-grounded viva questions and student answers per session
spanning 6 question archetypes, realistic conceptual reasoning tiers,
and diverse student linguistic registers.
"""

import random

QUESTION_ARCHETYPES = [
    "conceptual",
    "code_explanation",
    "why_how",
    "edge_case",
    "debugging_error",
    "alternative_implementation"
]


def generate_session_viva(session_id: str, code_record: dict, target_label: str, seed: int):
    random.seed(seed)
    concept = code_record["concept_area"]
    code_issues = code_record["identified_code_issues"]
    
    # 3 to 5 questions per session
    num_questions = random.choice([3, 4, 5])
    selected_archetypes = random.sample(QUESTION_ARCHETYPES, num_questions)
    
    viva_list = []
    
    for idx, archetype in enumerate(selected_archetypes, start=1):
        viva_id = f"VIVA_{session_id}_{idx}"
        
        if archetype == "conceptual":
            question = f"Can you explain the core theoretical principles of {concept} and how your implementation adheres to them?"
            if target_label == "Understood":
                ans = f"In this solution, {concept} ensures predictable state management. The data structures are chosen to maintain encapsulation and optimal time complexity without side effects."
                corr, comp, reas = "correct", "complete", "sound"
                miscon = "None"
                conf = round(random.uniform(0.92, 0.99), 2)
            elif target_label == "Partial Understanding":
                ans = f"It's about structuring data so we can loop over it easily. I know it handles values in memory, but I wasn't completely sure about the memory overhead or reference semantics."
                corr, comp, reas = "partially_correct", "partially_complete", "superficial"
                miscon = "Vague understanding of memory semantics"
                conf = round(random.uniform(0.78, 0.88), 2)
            else:
                ans = f"It just executes line by line. Variables in Python are automatically cloned whenever you pass them into any function, so nothing can ever change outside."
                corr, comp, reas = "incorrect", "incomplete", "flawed"
                miscon = "Confusion regarding pass-by-object-reference vs pass-by-value"
                conf = round(random.uniform(0.85, 0.96), 2)

        elif archetype == "code_explanation":
            question = "Walk me through lines 3 to 7 of your code. What is happening to the data at each step?"
            if target_label == "Understood":
                ans = "We initialize an accumulator, iterate through each element, validate that it matches the expected type and boundary, and append only verified values."
                corr, comp, reas = "correct", "complete", "sound"
                miscon = "None"
                conf = round(random.uniform(0.94, 0.99), 2)
            elif target_label == "Partial Understanding":
                ans = "We loop over the indices using range(len(...)) and grab each item by index. If the item is positive, it gets added to the final list."
                corr, comp, reas = "partially_correct", "complete", "sound"
                miscon = "None"
                conf = round(random.uniform(0.80, 0.90), 2)
            else:
                ans = "I'm removing bad items directly from the list while looping through it, which should immediately shrink the list and leave only good items."
                corr, comp, reas = "incorrect", "incomplete", "flawed"
                miscon = "List mutation during iteration index shifting misconception"
                conf = round(random.uniform(0.90, 0.98), 2)

        elif archetype == "why_how":
            question = "Why did you choose this specific control flow structure rather than an alternative approach?"
            if target_label == "Understood":
                ans = "A direct iteration approach avoids unnecessary index lookups and provides O(N) linear runtime with clean readability."
                corr, comp, reas = "correct", "complete", "sound"
                miscon = "None"
                conf = round(random.uniform(0.90, 0.98), 2)
            elif target_label == "Partial Understanding":
                ans = "I just used the loop structure I'm most familiar with. I considered a list comprehension but wasn't sure if it could handle multiple filter conditions."
                corr, comp, reas = "partially_correct", "partially_complete", "superficial"
                miscon = "Uncertainty with comprehension syntax"
                conf = round(random.uniform(0.75, 0.85), 2)
            else:
                ans = "Because initializing an empty default list in the function definition saves memory so Python doesn't have to recreate it every time."
                corr, comp, reas = "incorrect", "incomplete", "flawed"
                miscon = "Mutable default parameter persistence misconception"
                conf = round(random.uniform(0.88, 0.97), 2)

        elif archetype == "edge_case":
            question = "What happens if this function is called with an empty collection or unexpected data types like None or strings?"
            if target_label == "Understood":
                ans = "The guard clause at the entry point checks for falsy or non-collection inputs and gracefully returns an empty collection without raising unhandled exceptions."
                corr, comp, reas = "correct", "complete", "sound"
                miscon = "None"
                conf = round(random.uniform(0.92, 0.99), 2)
            elif target_label == "Partial Understanding":
                ans = "An empty collection will just finish the loop with zero iterations and return an empty list, but None or a string would probably throw a TypeError."
                corr, comp, reas = "partially_correct", "complete", "sound"
                miscon = "Incomplete defensive input validation"
                conf = round(random.uniform(0.80, 0.89), 2)
            else:
                ans = "An empty list will cause an error because range(1, len+1) will try to access index 1 which doesn't exist."
                corr, comp, reas = "incorrect", "incomplete", "flawed"
                miscon = "1-based indexing assumption in Python collections"
                conf = round(random.uniform(0.86, 0.95), 2)

        elif archetype == "debugging_error":
            question = "If an error were to occur during execution, what would be the most likely cause and how would you diagnose it?"
            if target_label == "Understood":
                ans = "The most probable fault would be heterogeneous elements failing type assertions, which is prevented by our isinstance check before evaluation."
                corr, comp, reas = "correct", "complete", "sound"
                miscon = "None"
                conf = round(random.uniform(0.91, 0.98), 2)
            elif target_label == "Partial Understanding":
                ans = "Probably an IndexError if an index exceeds the list length. I would add print statements inside the loop to inspect the current index."
                corr, comp, reas = "partially_correct", "complete", "sound"
                miscon = "None"
                conf = round(random.uniform(0.78, 0.88), 2)
            else:
                ans = f"The error reported was: {code_issues[:50]}. But I think Python's compiler made a mistake because my syntax looks totally normal."
                corr, comp, reas = "incorrect", "incomplete", "absent"
                miscon = "Refusal or inability to identify semantic logic errors"
                conf = round(random.uniform(0.88, 0.96), 2)

        else:  # alternative_implementation
            question = "Could this problem be solved using a different paradigm or data structure, and what would be the trade-offs?"
            if target_label == "Understood":
                ans = "Yes, we could use a generator expression or list comprehension for brevity, or a set if order preservation wasn't required and O(1) membership lookups were prioritized."
                corr, comp, reas = "correct", "complete", "sound"
                miscon = "None"
                conf = round(random.uniform(0.93, 0.99), 2)
            elif target_label == "Partial Understanding":
                ans = "You could use recursion, but it would probably hit the recursion depth limit if the list is big. A loop seems safer."
                corr, comp, reas = "partially_correct", "partially_complete", "superficial"
                miscon = "Superficial complexity assessment"
                conf = round(random.uniform(0.76, 0.86), 2)
            else:
                ans = "No, this is the only way Python allows this to be computed because lists cannot be converted into any other data type."
                corr, comp, reas = "incorrect", "incomplete", "flawed"
                miscon = "Severe misconception of Python type system and polymorphism"
                conf = round(random.uniform(0.89, 0.97), 2)

        viva_list.append({
            "session_id": session_id,
            "viva_id": viva_id,
            "question": question,
            "student_answer": ans,
            "target_concept": concept,
            "answer_correctness": corr,
            "answer_completeness": comp,
            "reasoning_quality": reas,
            "identified_misconception": miscon,
            "annotation_confidence": conf
        })
        
    return viva_list
