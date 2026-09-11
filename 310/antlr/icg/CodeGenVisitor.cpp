#include "CodeGenVisitor.h"
#include <algorithm>
using namespace std;

static const char *OUTDEC_ASM = R"asm(
OUTDEC:
	PUSH EBX
	PUSH ECX
	PUSH EDX
	PUSH ESI
	OR EAX, EAX
	JGE OUTDEC_POSITIVE
	NEG EAX
	PUSH EAX
	SUB ESP, 4
	MOV byte [ESP], '-'
	MOV EAX, 4
	MOV EBX, 1
	MOV ECX, ESP
	MOV EDX, 1
	INT 0x80
	ADD ESP, 4
	POP EAX
OUTDEC_POSITIVE:
	XOR ECX, ECX
	MOV EBX, 10
OUTDEC_DIGIT_LOOP:
	XOR EDX, EDX
	DIV EBX
	ADD DL, 30h
	PUSH EDX
	INC ECX
	TEST EAX, EAX
	JNZ OUTDEC_DIGIT_LOOP
	MOV ESI, ECX
	MOV EBX, 1
	MOV EDX, 1
OUTDEC_PRINT_LOOP:
	TEST ESI, ESI
	JZ OUTDEC_NEWLINE
	MOV EAX, 4
	MOV ECX, ESP
	INT 0x80
	ADD ESP, 4
	DEC ESI
	JMP OUTDEC_PRINT_LOOP
OUTDEC_NEWLINE:
	SUB ESP, 4
	MOV byte [ESP], 10
	MOV EAX, 4
	MOV ECX, ESP
	INT 0x80
	ADD ESP, 4
	POP ESI
	POP EDX
	POP ECX
	POP EBX
	RET
)asm";

// symbol lookup for codegen: current func er locals ba params dekhbo aage erpore global table.
// v te offset, isGlobal, isArray info rakhbo
bool CodeGenVisitor::findVar(const string &n, VarInfo &v)
{
    if (locals.count(n))
    {
        v = locals[n];
        return true;
    }
    if (globals.count(n))
    {
        v = globals[n];
        return true;
    }
    return false;
}

// recursively (name, elementCount) collect korbo decl list theke, left to right order
static void collectDecls(CSubsetParser::Declaration_listContext *d, vector<pair<string, int>> &o)
{
    if (!d)
        return;
    if (d->declaration_list())
        collectDecls(d->declaration_list(), o);
    o.push_back({d->ID()->getText(), d->LTHIRD() ? stoi(d->CONST_INT()->getText()) : 1});
}

// recursively (type, paramName) collect korbo param list theke
static void collectParams(CSubsetParser::Parameter_listContext *p, vector<pair<string, string>> &o)
{
    if (!p)
        return;
    if (p->parameter_list())
        collectParams(p->parameter_list(), o);
    o.push_back({p->type_specifier() ? p->type_specifier()->getText() : "int",
                 p->ID() ? p->ID()->getText() : ""});
}

// recursively arg expr collect korbo
static void collectArgsRec(CSubsetParser::ArgumentsContext *a,
                           vector<CSubsetParser::Logic_expressionContext *> &o)
{
    if (!a)
        return;
    if (a->arguments())
        collectArgsRec(a->arguments(), o);
    o.push_back(a->logic_expression());
}

// aage whole compound stmt walk kore erpore prottek word gunbo
static int declWords(CSubsetParser::Declaration_listContext *d)
{
    int w = 0;
    while (d)
    {
        w += d->LTHIRD() ? stoi(d->CONST_INT()->getText()) : 1;
        d = d->declaration_list();
    }
    return w;
}

static int stmtWords(CSubsetParser::StatementContext *s);

static int stmtsWords(CSubsetParser::StatementsContext *s)
{
    return (s->statements() ? stmtsWords(s->statements()) : 0) +
           (s->statement() ? stmtWords(s->statement()) : 0);
}
static int stmtWords(CSubsetParser::StatementContext *s)
{
    int w = s->var_declaration() ? declWords(s->var_declaration()->declaration_list()) : 0;
    if (s->compound_statement() && s->compound_statement()->statements())
        w += stmtsWords(s->compound_statement()->statements());
    if (s->statement(0))
        w += stmtWords(s->statement(0)); // IF/WHILE/FOR bodies
    if (s->statement(1))
        w += stmtWords(s->statement(1)); // ELSE body
    return w;
}

// entry point
// fasm header likhe, data segment likhe, on the fly maintain kore temp.asm e rakhlam
// sheshe temp file append korlam, ar outdec add korlam
void CodeGenVisitor::generate(CSubsetParser::StartContext *tree, const string &path)
{
    asmFile.open(path);
    codeFile.open("temp.asm");
    asmFile << "format ELF executable 3\nentry main\n\nsegment readable writeable\n";
    tree->accept(this);
    asmFile << "\nsegment readable executable\n";
    codeFile.close();
    ifstream t("temp.asm");
    asmFile << t.rdbuf(); // append streamed code
    t.close();
    asmFile << OUTDEC_ASM; // println procedure
    asmFile.close();
}

// start: program - nothing to emit, just walk the program
std::any CodeGenVisitor::visitStart(CSubsetParser::StartContext *c)
{
    visit(c->program());
    return nullptr;
}

// program: program unit | unit- visits in source, top to bottom order
std::any CodeGenVisitor::visitProgram(CSubsetParser::ProgramContext *c)
{
    if (c->program())
        visit(c->program());
    visit(c->unit());
    return nullptr;
}

// unit : var_decl | func_def | func_decl
// a func_decl is only a prototype, no assembly at all
std::any CodeGenVisitor::visitUnit(CSubsetParser::UnitContext *c)
{
    if (c->var_declaration())
        visit(c->var_declaration());
    else if (c->func_definition())
        visit(c->func_definition());
    return nullptr; // func_declaration: prototype, no code
}

std::any CodeGenVisitor::visitFunc_declaration(CSubsetParser::Func_declarationContext *) { return nullptr; }

std::any CodeGenVisitor::visitVar_declaration(CSubsetParser::Var_declarationContext *c)
{
    vector<pair<string, int>> ds;
    collectDecls(c->declaration_list(), ds);
    for (auto &d : ds)
    {
        VarInfo v;
        v.isArray = d.second > 1;
        v.size = d.second;
        if (!inFunction)
        {
            // global -> data segment
            v.isGlobal = true;
            globals[d.first] = v;
            asmFile << d.first << " dd " << d.second << " dup(0)\n";
        }
        else
        {
            // local -> stack slot(s)
            v.offset = nextLocal;      // elem0/scalar slot
            nextLocal -= 4 * d.second; // grow the frame downward
            locals[d.first] = v;
        }
    }
    return nullptr;
}

std::any CodeGenVisitor::visitFunc_definition(CSubsetParser::Func_definitionContext *c)
{
    curFunc = c->ID()->getText();
    inFunction = true;
    locals.clear();
    nextParam = 8;
    nextLocal = -4;
    paramCount = 0;
    // reg params (stack slots) before the body is visited
    vector<pair<string, string>> ps;
    collectParams(c->parameter_list(), ps);
    for (auto &p : ps)
    {
        VarInfo v;
        v.isParam = true;
        v.offset = nextParam;
        nextParam += 4;
        paramCount++;
        if (!p.second.empty())
            locals[p.second] = v;
    }
    // prescan so the prologue knows the total local space
    int space = 4 * (c->compound_statement()->statements() ? stmtsWords(c->compound_statement()->statements()) : 0);
    emitLabel(curFunc);                   // func entry level
    emit("PUSH EBP");                     // save caller's fp
    emit("MOV EBP, ESP");                 // establish frame
    emit("SUB ESP, " + to_string(space)); // allocate locals
    visit(c->compound_statement());       // stream the body
    emitLabel(curFunc + "_exit");         // return stmt jump here
    if (curFunc == "main")
    {
        // main terminated the process, sys_exit(0)
        emit("MOV EAX, 1");
        emit("XOR EBX, EBX");
        emit("INT 0x80");
    }
    emit("ADD ESP, " + to_string(space)); // release locals
    emit("POP EBP");                      // restore caller's frame
    emit("RET " + to_string(paramCount * 4));
    codeFile << "\n";
    inFunction = false;
    curFunc = "";
    return nullptr;
}

// compound stmt/stmts: walk children in order
// no scopes are needed for codegen, every local lives in the func frame
std::any CodeGenVisitor::visitCompound_statement(CSubsetParser::Compound_statementContext *c)
{
    if (c->statements())
        visit(c->statements());
    return nullptr;
}
std::any CodeGenVisitor::visitStatements(CSubsetParser::StatementsContext *c)
{
    if (c->statements())
        visit(c->statements());
    visit(c->statement());
    return nullptr;
}
std::any CodeGenVisitor::visitExpression_statement(CSubsetParser::Expression_statementContext *c)
{
    genExprStmt(c);
    return nullptr;
}

// statements full
std::any CodeGenVisitor::visitStatement(CSubsetParser::StatementContext *c)
{
    if (c->var_declaration())
        return visit(c->var_declaration());
    if (c->compound_statement())
        return visit(c->compound_statement());
    if (c->PRINTLN())
    {
        VarInfo v;
        findVar(c->ID()->getText(), v);
        comment("Line " + to_string(c->getStart()->getLine()) + ": println(" + c->ID()->getText() + ")");
        emit("PUSH EAX");
        if (v.isGlobal)
            emit("MOV EAX, [" + c->ID()->getText() + "]");
        else
            emit("MOV EAX, [" + ebpOff(v.offset) + "]");
        emit("CALL OUTDEC");
        emit("POP EAX");
        return nullptr;
    }
    if (c->RETURN())
    {
        comment("Line " + to_string(c->getStart()->getLine()) + ": return");
        genExpression(c->expression());
        emit("JMP " + curFunc + "_exit");
        return nullptr;
    }
    if (c->IF() && c->ELSE())
    {
        comment("Line " + to_string(c->getStart()->getLine()) + ": if-else");
        string Le = newLabel(), Lend = newLabel();
        genExpression(c->expression());
        emit("TEST EAX, EAX");
        emit("JE " + Le);
        visit(c->statement(0));
        emit("JMP " + Lend);
        emitLabel(Le);
        visit(c->statement(1));
        emitLabel(Lend);
        return nullptr;
    }
    if (c->IF())
    {
        comment("Line " + to_string(c->getStart()->getLine()) + ": if");
        string Lend = newLabel();
        genExpression(c->expression());
        emit("TEST EAX, EAX");
        emit("JE " + Lend);
        visit(c->statement(0));
        emitLabel(Lend);
        return nullptr;
    }
    if (c->WHILE())
    {
        comment("Line " + to_string(c->getStart()->getLine()) + ": while");
        string Ls = newLabel(), Lend = newLabel();
        emitLabel(Ls);
        genExpression(c->expression());
        emit("TEST EAX, EAX");
        emit("JE " + Lend);
        visit(c->statement(0));
        emit("JMP " + Ls);
        emitLabel(Lend);
        return nullptr;
    }
    if (c->FOR())
    {
        comment("Line " + to_string(c->getStart()->getLine()) + ": for");
        genExprStmt(c->expression_statement(0)); // init
        string Ls = newLabel(), Lend = newLabel();
        emitLabel(Ls);
        if (c->expression_statement(1)->expression()) // empty condition == always true
        {
            genExprStmt(c->expression_statement(1));
            emit("TEST EAX, EAX");
            emit("JE " + Lend);
        }
        visit(c->statement(0));         // body
        genExpression(c->expression()); // increment
        emit("JMP " + Ls);
        emitLabel(Lend);
        return nullptr;
    }
    // for bare semicolons
    if (!c->expression_statement().empty())
    {
        comment("Line " + to_string(c->getStart()->getLine()) + ": expression_statement");
        genExprStmt(c->expression_statement(0));
    }
    return nullptr;
}

// expressions
void CodeGenVisitor::genExprStmt(CSubsetParser::Expression_statementContext *es)
{
    if (es && es->expression())
        genExpression(es->expression());
}

void CodeGenVisitor::genExpression(CSubsetParser::ExpressionContext *e)
{
    if (!e)
        return;
    if (e->ASSIGNOP())
        genAssign(e->variable(), e->logic_expression());
    else
        genLogic(e->logic_expression());
}

void CodeGenVisitor::genAssign(CSubsetParser::VariableContext *l, CSubsetParser::Logic_expressionContext *r)
{
    VarInfo v;
    findVar(l->ID()->getText(), v);
    string n = l->ID()->getText();
    if (v.isArray && l->LTHIRD())
    {
        genLogic(r);                    // RHS first (it may clobber ESI/EBX/EAX)
        emit("PUSH EAX");               // save it
        genExpression(l->expression()); // now compute LHS byte offset
        emit("MOV EBX, 4");
        emit("MUL EBX");
        if (v.isGlobal)
            emit("MOV ESI, EAX");
        else
        {
            emit("ADD EAX, " + to_string(-v.offset));
            emit("MOV ESI, EAX");
            emit("NEG ESI");
        }
        emit("POP EAX");
        if (v.isGlobal)
            emit("MOV [" + n + "+ESI], EAX");
        else
            emit("MOV [EBP+ESI], EAX");
    }
    else
    {
        genLogic(r);
        if (v.isGlobal)
            emit("MOV [" + n + "], EAX");
        else
            emit("MOV [" + ebpOff(v.offset) + "], EAX");
    }
}

// loading a var val into EAX, phase 1: scalar loads only + phase 2: did the array as well
void CodeGenVisitor::genLoadVariable(CSubsetParser::VariableContext *v)
{
    VarInfo vi;
    findVar(v->ID()->getText(), vi);
    string n = v->ID()->getText();
    if (vi.isArray && v->LTHIRD())
    {
        genExpression(v->expression());
        emit("MOV EBX, 4");
        emit("MUL EBX");
        if (vi.isGlobal)
        {
            emit("MOV EBX, EAX");
            emit("MOV EAX, [" + n + "+EBX]");
        }
        else
        {
            emit("ADD EAX, " + to_string(-vi.offset));
            emit("MOV ESI, EAX");
            emit("NEG ESI");
            emit("MOV EAX, [EBP+ESI]");
        }
    }
    else if (vi.isGlobal)
        emit("MOV EAX, [" + n + "]");
    else
        emit("MOV EAX, [" + ebpOff(vi.offset) + "]");
}

// logic_expr
void CodeGenVisitor::genLogic(CSubsetParser::Logic_expressionContext *c)
{
    if (c->LOGICOP())
    {
        string op = c->LOGICOP()->getText(), Ls = newLabel(), Ln = newLabel();
        genRel(c->rel_expression(0)); // left
        emit("TEST EAX, EAX");
        emit((op == "&&" ? "JE " : "JNE ") + Ls); // short-circuit jump
        genRel(c->rel_expression(1));             // right only if needed
        emit("JMP " + Ln);
        emitLabel(Ls);
        emit("MOV EAX, " + string(op == "&&" ? "0" : "1"));
        emitLabel(Ln);
    }
    else
        genRel(c->rel_expression(0));
}

// rel_expr - CMP + signed conditional jump producing a boolean
void CodeGenVisitor::genRel(CSubsetParser::Rel_expressionContext *c)
{
    if (c->RELOP())
    {
        string op = c->RELOP()->getText(), j = "JE";
        if (op == "<")
            j = "JL";
        else if (op == ">")
            j = "JG";
        else if (op == "<=")
            j = "JLE";
        else if (op == ">=")
            j = "JGE";
        else if (op == "!=")
            j = "JNE";
        string Lt = newLabel(), Le = newLabel();
        genSimple(c->simple_expression(1)); // right first
        emit("PUSH EAX");
        genSimple(c->simple_expression(0)); // left
        emit("POP EBX");
        emit("CMP EAX, EBX");
        emit(j + " " + Lt); // true -> 1
        emit("MOV EAX, 0");
        emit("JMP " + Le);
        emitLabel(Lt);
        emit("MOV EAX, 1");
        emitLabel(Le);
    }
    else
        genSimple(c->simple_expression(0));
}

// simple expr - ADD/SUB via right first push, left in EAX, POP EBX
void CodeGenVisitor::genSimple(CSubsetParser::Simple_expressionContext *c)
{
    if (c->ADDOP())
    {
        string op = c->ADDOP()->getText();
        genTerm(c->term());
        emit("PUSH EAX");
        genSimple(c->simple_expression());
        emit("POP EBX");
        emit(op == "+" ? "ADD EAX, EBX" : "SUB EAX, EBX");
    }
    else
        genTerm(c->term());
}

// term - MUL/DIV/MOD. DIV needs EDX zeroed; MOD takes the remainder.
void CodeGenVisitor::genTerm(CSubsetParser::TermContext *c)
{
    if (c->MULOP())
    {
        string op = c->MULOP()->getText();
        genUnary(c->unary_expression()); // right opp
        emit("PUSH EAX");
        genTerm(c->term()); // left operand, dividend
        emit("POP EBX");
        if (op == "*")
            emit("MUL EBX");
        else
        {
            emit("XOR EDX, EDX"); // clear high half for DIV
            emit("DIV EBX");
            if (op == "%")
                emit("MOV EAX, EDX"); // remainder becomes the value
        }
    }
    else
        genUnary(c->unary_expression());
}

// unary_expression - unary minus (NEG) and logical NOT(TEST+jumps)
void CodeGenVisitor::genUnary(CSubsetParser::Unary_expressionContext *c)
{
    if (c->ADDOP())
    {
        genUnary(c->unary_expression());
        if (c->ADDOP()->getText() == "-")
            emit("NEG EAX");
        // unary '+'
    }
    else if (c->NOT())
    {
        // !x : 1 if x==0 else 0
        genUnary(c->unary_expression());
        string Lt = newLabel(), Le = newLabel();
        emit("TEST EAX, EAX");
        emit("JNE " + Lt);
        emit("MOV EAX, 1");
        emit("JMP " + Le);
        emitLabel(Lt);
        emit("MOV EAX, 0");
        emitLabel(Le);
    }
    else
        genFactor(c->factor());
}

// factor- vars, calls, brackets
void CodeGenVisitor::genFactor(CSubsetParser::FactorContext *c)
{
    // plain var
    if (c->variable() && !c->INCOP() && !c->DECOP())
    {
        genLoadVariable(c->variable());
        return;
    }
    // postfix ++/--; PUSH old, INC/DEC memory, POP old
    if (c->variable() && (c->INCOP() || c->DECOP()))
    {
        VarInfo v;
        findVar(c->variable()->ID()->getText(), v);
        string n = c->variable()->ID()->getText(), addr;
        if (v.isArray && c->variable()->LTHIRD())
        {
            genExpression(c->variable()->expression());
            emit("MOV EBX, 4");
            emit("MUL EBX");
            if (v.isGlobal)
                emit("MOV ESI, EAX");
            else
            {
                emit("ADD EAX, " + to_string(-v.offset));
                emit("MOV ESI, EAX");
                emit("NEG ESI");
            }
            addr = v.isGlobal ? "[" + n + "+ESI]" : "[EBP+ESI]";
        }
        else
            addr = v.isGlobal ? "[" + n + "]" : "[" + ebpOff(v.offset) + "]";
        emit("PUSH dword " + addr); // old value
        emit(string(c->INCOP() ? "INC" : "DEC") + " dword " + addr);
        emit("POP EAX"); // result = old value
        return;
    }

    // call: args right-to-left, callee cleanup
    if (c->ID() && c->LPAREN()) 
    {
        vector<CSubsetParser::Logic_expressionContext *> a;
        if (c->argument_list() && c->argument_list()->arguments())
            collectArgsRec(c->argument_list()->arguments(), a);
        for (auto it = a.rbegin(); it != a.rend(); ++it)
        {
            genLogic(*it);
            emit("PUSH EAX");
        }
        // return value arrives in EAX
        emit("CALL " + c->ID()->getText());
        return;
    }
    if (c->LPAREN())
    {
        genExpression(c->expression());
        return; // expr
    }
    if (c->CONST_INT())
    {
        emit("MOV EAX, " + c->CONST_INT()->getText());
        return;
    }
    // floats not required by the spec
    if (c->CONST_FLOAT())
    {
        emit("MOV EAX, " + to_string((int)stod(c->CONST_FLOAT()->getText())));
        return;
    }
}