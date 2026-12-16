"""
DeepMisconception Process Events Generator (Modality 3)
Generates chronological coding-process event sequences reflecting authentic
IDE development trajectories, debugging interventions, error traces,
and testing cycles.
"""

import random
from datetime import datetime, timedelta

def generate_session_process_events(session_id: str, code_record: dict, target_label: str, seed: int):
    random.seed(seed)
    code = code_record["python_code"]
    code_len = len(code)
    
    # Base start timestamp
    start_time = datetime(2026, 11, 20, 10, 0, 0) + timedelta(minutes=random.randint(0, 1200))
    current_time = start_time
    
    events = []
    event_seq = 1
    
    def add_event(ev_type, desc, c_ins=0, c_del=0, exec_res="none", err="none", dbg="none", test_res="none", gap_s=5):
        nonlocal current_time, event_seq
        current_time += timedelta(seconds=gap_s)
        snap_ref = f"SNAP_{session_id}_{event_seq:03d}"
        ev = {
            "session_id": session_id,
            "event_id": f"EVT_{session_id}_{event_seq:03d}",
            "timestamp": current_time.isoformat() + "Z",
            "event_type": ev_type,
            "event_description": desc,
            "characters_inserted": int(c_ins),
            "characters_deleted": int(c_del),
            "code_snapshot_reference": snap_ref,
            "execution_result": exec_res,
            "error_type": err,
            "debug_action": dbg,
            "test_result": test_res
        }
        events.append(ev)
        event_seq += 1

    # 1. Initial idle planning
    plan_idle = random.randint(30, 90) if target_label == "Understood" else random.randint(40, 180)
    add_event("idle", "Initial problem comprehension and architecture planning", gap_s=plan_idle)
    
    # 2. Function definition insertion
    fn_def_chars = random.randint(35, 60)
    add_event("insert", "Defined function header and docstring", c_ins=fn_def_chars, gap_s=random.randint(10, 25))
    
    # 3. Core loop / structure
    chunk1 = random.randint(40, 80)
    add_event("insert", "Implemented core iteration and logic", c_ins=chunk1, gap_s=random.randint(15, 35))
    
    # Occasional paste event
    has_paste = random.random() < (0.25 if target_label == "Understood" else 0.40)
    if has_paste:
        paste_amt = random.randint(20, 50)
        add_event("paste", "Pasted helper code snippet or test array", c_ins=paste_amt, gap_s=random.randint(5, 15))
        
    # First execution attempt
    first_run_gap = random.randint(15, 45)
    add_event("run", "First execution attempt to verify basic structure", exec_res="success" if target_label == "Understood" else "runtime_error", gap_s=first_run_gap)
    
    if target_label == "Understood":
        # Understood trajectory: Clean syntax, minor edits, comprehensive testing
        add_event("edit", "Refined condition boundaries and added type check", c_ins=random.randint(20, 35), c_del=random.randint(5, 12), gap_s=random.randint(15, 30))
        add_event("save", "Saved script state", gap_s=random.randint(3, 8))
        
        # Testing cycle
        add_event("test", "Ran test suite: basic valid input", exec_res="test_pass", test_res="pass", gap_s=random.randint(10, 20))
        add_event("test", "Ran test suite: edge case boundary (empty/negative)", exec_res="test_pass", test_res="pass", gap_s=random.randint(12, 25))
        add_event("test", "Ran test suite: performance scale test", exec_res="test_pass", test_res="pass", gap_s=random.randint(15, 30))
        add_event("save", "Final submission save", gap_s=random.randint(5, 10))
        
    elif target_label == "Partial Understanding":
        # Partial understanding: Some errors, debugging, partial tests
        add_event("syntax_error", "Indentation or colon omission detected", err="IndentationError", gap_s=random.randint(10, 20))
        add_event("debug", "Corrected block indentation", dbg="fixed_indentation", c_ins=4, c_del=2, gap_s=random.randint(15, 35))
        add_event("edit", "Adjusted range indexing boundaries", c_ins=random.randint(15, 30), c_del=random.randint(8, 18), gap_s=random.randint(20, 45))
        add_event("run", "Execution re-attempt after debug", exec_res="success", gap_s=random.randint(10, 25))
        add_event("revision", "Refactored return condition", c_ins=random.randint(10, 20), c_del=random.randint(5, 15), gap_s=random.randint(25, 60))
        add_event("test", "Ran test suite: sample input", exec_res="test_pass", test_res="pass", gap_s=random.randint(15, 30))
        add_event("test", "Ran test suite: edge case input", exec_res="test_fail", test_res="fail", gap_s=random.randint(15, 35))
        add_event("save", "Saved submission checkpoint", gap_s=random.randint(5, 12))
        
    else:  # Possible Misconception
        # Struggling trajectory: repeated runtime errors, unsuccessful debug, failing tests
        add_event("runtime_error", "Runtime fault triggered during execution", err="IndexError", gap_s=random.randint(15, 35))
        add_event("debug", "Attempted ad-hoc print statement debugging", dbg="added_print", c_ins=18, gap_s=random.randint(20, 50))
        add_event("delete", "Deleted print statements and altered loop limit", c_del=random.randint(15, 30), gap_s=random.randint(15, 30))
        add_event("edit", "Trial-and-error adjustment to loop boundaries", c_ins=random.randint(10, 25), c_del=random.randint(8, 20), gap_s=random.randint(20, 40))
        add_event("run", "Repeated execution attempt with unresolved misconception", exec_res="runtime_error", err="IndexError", gap_s=random.randint(15, 30))
        add_event("revision", "Substituted alternate unvalidated variable expression", c_ins=random.randint(12, 28), c_del=random.randint(10, 22), gap_s=random.randint(30, 70))
        add_event("test", "Ran test suite: sample verification", exec_res="test_fail", test_res="fail", gap_s=random.randint(20, 40))
        add_event("idle", "Long pause trying to understand error trace", gap_s=random.randint(60, 180))
        add_event("save", "Forced save of incomplete/erroneous code", gap_s=random.randint(5, 15))
        
    return events
