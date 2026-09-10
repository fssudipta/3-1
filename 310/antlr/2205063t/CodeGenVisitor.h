#pragma once
#include "antlr4-runtime.h"
#include "CSubsetParser.h"
#include "CSubsetBaseVisitor.h"
#include <fstream>
#include <map>
#include <vector>
#include <string>
using namespace std;

struct VarInfo {
    bool isArray = false, isGlobal = false, isParam = false;
    int size = 1, offset = 0;
};

struct Decl {
    string name;
    int size;
    CSubsetParser::Logic_expressionContext *init;
};

class CodeGenVisitor : public CSubsetBaseVisitor {
public:
    void generate(CSubsetParser::StartContext *tree, const string &outPath);
    any visitStart(CSubsetParser::StartContext *ctx) override;
    any visitProgram(CSubsetParser::ProgramContext *ctx) override;
    any visitUnit(CSubsetParser::UnitContext *ctx) override;
    any visitFunc_declaration(CSubsetParser::Func_declarationContext *ctx) override;
    any visitFunc_definition(CSubsetParser::Func_definitionContext *ctx) override;
    any visitVar_declaration(CSubsetParser::Var_declarationContext *ctx) override;
    any visitCompound_statement(CSubsetParser::Compound_statementContext *ctx) override;
    any visitStatements(CSubsetParser::StatementsContext *ctx) override;
    any visitStatement(CSubsetParser::StatementContext *ctx) override;
    any visitExpression_statement(CSubsetParser::Expression_statementContext *ctx) override;

private:
    ofstream asmFile, codeFile;
    map<string, VarInfo> globals, locals;
    string curFunc; bool inFunction = false;
    int paramCount = 0, nextLocal = -4, nextParam = 8, labelCounter = 0;

    void emit(const string &s)      { codeFile << "\t" << s << "\n"; }
    void emitLabel(const string &l) { codeFile << l << ":\n"; }
    void comment(const string &s)   { codeFile << "; " << s << "\n"; }
    string newLabel() { return "L" + to_string(labelCounter++); }
    string ebpOff(int o){ return o>=0 ? "EBP+"+to_string(o) : "EBP-"+to_string(-o); }
    bool findVar(const string &n, VarInfo &v);

    void genCompound(CSubsetParser::VariableContext *l, const string &op, CSubsetParser::ExpressionContext *r);
    void genExpression(CSubsetParser::ExpressionContext *e);
    void genExprStmt(CSubsetParser::Expression_statementContext *es);
    void genAssign(CSubsetParser::VariableContext *l, CSubsetParser::ExpressionContext *r);
    void genLogic(CSubsetParser::Logic_expressionContext *c);
    void genAnd(CSubsetParser::And_expressionContext *c);
    void genRel(CSubsetParser::Rel_expressionContext *c);
    void genSimple(CSubsetParser::Simple_expressionContext *c);
    void genTerm(CSubsetParser::TermContext *c);
    void genUnary(CSubsetParser::Unary_expressionContext *c);
    void genFactor(CSubsetParser::FactorContext *c);
    void genLoadVariable(CSubsetParser::VariableContext *v);
};

void optimizeFile(const string &in, const string &out);