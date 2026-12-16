"""
DeepMisconception Label Assignment Engine (Stage 6)
Assigns primary multimodal ground truth labels using qualitative pedagogical rubrics
synthesized across code, viva, and process evidence.
Handles Insufficient Evidence cases (~8% borderline, ~3% cross-modal conflict).
"""

import random

def assign_session_label(session_id: str, code_record: dict, viva_records: list, process_features: dict, target_class: str, is_borderline: bool, is_conflict: bool, seed: int):
    random.seed(seed)
    
    if is_borderline or is_conflict:
        evidence_status = "Insufficient Evidence"
        conf = round(random.uniform(0.60, 0.74), 2)
    else:
        evidence_status = "Sufficient Evidence"
        conf = round(random.uniform(0.88, 0.98), 2)

    concept = code_record["concept_area"]
    
    if target_class == "Understood":
        ground_truth_label = "Understood"
        code_ev = f"Idiomatic Python implementation for {concept}; passed all acceptance tests; appropriate boundary guards."
        viva_ev = "Student provided rigorous, sound explanations for design trade-offs and edge-case handling across all questions."
        proc_ev = f"Smooth development trajectory with {process_features['n_tests']} tests executed and zero unresolved runtime errors."
        
        if is_conflict:
            rationale = "Cross-modal conflict: Code passed all tests and process was clean, but viva responses showed hesitation on complexity trade-offs. Flagged for review."
            conf = round(random.uniform(0.65, 0.72), 2)
        elif is_borderline:
            rationale = "Borderline: Solution is robust but student used slightly informal variable naming and minimal inline comments. Rated Understood with caution."
        else:
            rationale = "Comprehensive evidence of conceptual mastery across code correctness, coherent verbal justification, and structured testing behavior."

    elif target_class == "Partial Understanding":
        ground_truth_label = "Partial Understanding"
        code_ev = f"Functionally correct for primary cases, but lacks defensive handling for edge cases or non-standard inputs."
        viva_ev = "Student understands general algorithmic flow but exhibited gaps in memory model and parameter mutation semantics."
        proc_ev = f"Encountered {process_features['n_errors']} error(s) during authoring; resolved syntax issues through iterative debugging."
        
        if is_conflict:
            rationale = "Cross-modal conflict: Student explained concepts with high verbal fluency, but submitted code that misses zero/empty boundary cases."
            conf = round(random.uniform(0.64, 0.73), 2)
        elif is_borderline:
            rationale = "Borderline: Border between Partial Understanding and Understood; code works on most inputs but viva explanations were slightly superficial."
        else:
            rationale = "Consistent evidence of partial competence: working prototype with minor gaps in rigorous edge-case analysis and theoretical grounding."

    else:  # Possible Misconception
        ground_truth_label = "Possible Misconception"
        code_ev = f"Code exhibits systematic conceptual error ({code_record['identified_code_issues'][:60]})."
        viva_ev = "Student viva responses demonstrate consistent flawed reasoning regarding object references, iteration mechanics, or scope."
        proc_ev = f"Persistent debugging cycle with {process_features['n_errors']} error(s) and failing test suite."
        
        if is_conflict:
            rationale = "Cross-modal conflict: Student submitted correct-looking code from memory/reference, but viva answers reveal total misconception of underlying data flow."
            conf = round(random.uniform(0.62, 0.71), 2)
        elif is_borderline:
            rationale = "Borderline: Error could be interpreted as careless syntax slip or deep misconception; viva indicates ambiguous mental model."
        else:
            rationale = "Definitive evidence of misconception: persistent code failure aligned with flawed student verbal reasoning across multiple viva turns."

    return {
        "session_id": session_id,
        "ground_truth_label": ground_truth_label,
        "evidence_status": evidence_status,
        "label_rationale": rationale,
        "supporting_code_evidence": code_ev,
        "supporting_viva_evidence": viva_ev,
        "supporting_process_evidence": proc_ev,
        "annotation_confidence": conf
    }
