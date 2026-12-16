"""
DeepMisconception Code Diversity & Duplicate Detection Engine
Calculates exact code similarity and AST syntactic structure diversity.
"""

import ast
import pandas as pd

class ASTStructureNormalizer(ast.NodeTransformer):
    """
    Normalizes variable names and literals while preserving full AST grammar node types
    (functions, loops, branches, calls, classes, try/except, yields, comprehensions, etc.).
    """
    def visit_Name(self, node):
        node.id = "id"
        return node

    def visit_Constant(self, node):
        if isinstance(node.value, (int, float)):
            node.value = 0
        elif isinstance(node.value, str):
            node.value = "s"
        elif isinstance(node.value, bool):
            node.value = True
        return node

    def visit_arg(self, node):
        node.arg = "p"
        return node

    def visit_FunctionDef(self, node):
        node.name = "fn"
        node.decorator_list = []
        self.generic_visit(node)
        return node

    def visit_ClassDef(self, node):
        node.name = "Cls"
        node.decorator_list = []
        self.generic_visit(node)
        return node


def normalize_python_ast(code_str: str) -> str:
    try:
        tree = ast.parse(code_str)
        normalizer = ASTStructureNormalizer()
        normalized_tree = normalizer.visit(tree)
        return ast.dump(normalized_tree)
    except Exception:
        return "PARSE_ERROR"


def analyze_code_diversity(code_df: pd.DataFrame):
    total = len(code_df)
    unique_exact = code_df["python_code"].nunique()
    exact_dup_rate = round((total - unique_exact) / total * 100, 2)
    
    ast_structures = code_df["python_code"].apply(normalize_python_ast)
    unique_ast = ast_structures.nunique()
    ast_diversity_ratio = round(unique_ast / total * 100, 2)
    
    return {
        "total_submissions": total,
        "unique_exact_codes": unique_exact,
        "exact_duplicate_rate": exact_dup_rate,
        "unique_ast_structures": unique_ast,
        "ast_diversity_ratio": ast_diversity_ratio
    }
