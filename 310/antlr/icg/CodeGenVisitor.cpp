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

static void collectDecls(CSubsetParser::Declaration_listContext *d, vector<Decl> &o)
{
    if (!d)
        return;
    if (d->declaration_list())
        collectDecls(d->declaration_list(), o);
    if (d->LTHIRD())
    {
        o.push_back({d->ID()->getText(), stoi(d->CONST_INT()->getText()), nullptr});
    }
    else if (d->ASSIGNOP())
    {
        o.push_back({d->ID()->getText(), 1, d->logic_expression()});
    }
    else
    {
        o.push_back({d->ID()->getText(), 1, nullptr});
    }
}

static void collectParams(CSubsetParser::Parameter_listContext *p, vector<pair<string, string>> &o)
{
    if (!p)
        return;
    if (p->parameter_list())
        collectParams(p->parameter_list(), o);
    o.push_back({p->type_specifier() ? p->type_specifier()->getText() : "int",
                 p->ID() ? p->ID()->getText() : ""});
}

static void collectArgsRec(CSubsetParser::ArgumentsContext *a,
                           vector<CSubsetParser::Logic_expressionContext *> &o)
{
    if (!a)
        return;
    if (a->arguments())
        collectArgsRec(a->arguments(), o);
    o.push_back(a->logic_expression());
}

static void collectPrintIds(CSubsetParser::Println_listContext *p, vector<string> &o)
{
    if (!p)
        return;
    if (p->println_list())
        collectPrintIds(p->println_list(), o);
    o.push_back(p->ID()->getText());
}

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
        w += stmtWords(s->statement(0));
    if (s->statement(1))
        w += stmtWords(s->statement(1));
    return w;
}

void CodeGenVisitor::generate(CSubsetParser::StartContext *tree, const string &path)
{
    asmFile.open(path);
    codeFile.open("temp.asm");
    asmFile << "format ELF executable 3\nentry main\n\nsegment readable writeable\n";
    tree->accept(this);
    asmFile << "\nsegment readable executable\n";
    codeFile.close();
    ifstream t("temp.asm");
    asmFile << t.rdbuf();
    t.close();
    asmFile << OUTDEC_ASM;
    asmFile.close();
}

std::any CodeGenVisitor::visitStart(CSubsetParser::StartContext *c)
{
    visit(c->program());
    return nullptr;
}
std::any CodeGenVisitor::visitProgram(CSubsetParser::ProgramContext *c)
{
    if (c->program())
        visit(c->program());
    visit(c->unit());
    return nullptr;
}
std::any CodeGenVisitor::visitUnit(CSubsetParser::UnitContext *c)
{
    if (c->var_declaration())
        visit(c->var_declaration());
    else if (c->func_definition())
        visit(c->func_definition());
    return nullptr;
}
std::any CodeGenVisitor::visitFunc_declaration(CSubsetParser::Func_declarationContext *) { return nullptr; }

std::any CodeGenVisitor::visitVar_declaration(CSubsetParser::Var_declarationContext *c)
{
    vector<Decl> ds;
    collectDecls(c->declaration_list(), ds);
    for (auto &d : ds)
    {
        VarInfo v;
        v.isArray = d.size > 1;
        v.size = d.size;
        if (!inFunction)
        {
            v.isGlobal = true;
            globals[d.name] = v;
            asmFile << d.name << " dd " << d.size << " dup(0)\n";
        }
        else
        {
            v.offset = nextLocal;
            nextLocal -= 4 * d.size;
            locals[d.name] = v;
            if (d.size == 1 && d.init)
            {
                genLogic(d.init);
                emit("MOV [" + ebpOff(v.offset) + "], EAX");
            }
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
    int space = 4 * (c->compound_statement()->statements() ? stmtsWords(c->compound_statement()->statements()) : 0);
    emitLabel(curFunc);
    emit("PUSH EBP");
    emit("MOV EBP, ESP");
    emit("SUB ESP, " + to_string(space));
    visit(c->compound_statement());
    emitLabel(curFunc + "_exit");
    if (curFunc == "main")
    {
        emit("MOV EAX, 1");
        emit("XOR EBX, EBX");
        emit("INT 0x80");
    }
    emit("ADD ESP, " + to_string(space));
    emit("POP EBP");
    emit("RET " + to_string(paramCount * 4));
    codeFile << "\n";
    inFunction = false;
    curFunc = "";
    return nullptr;
}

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

std::any CodeGenVisitor::visitStatement(CSubsetParser::StatementContext *c)
{
    if (c->var_declaration())
        return visit(c->var_declaration());
    if (c->compound_statement())
        return visit(c->compound_statement());

    if (c->PRINTLN())
    {
        vector<string> ids;
        if (c->println_list())
            collectPrintIds(c->println_list(), ids);
        else
            ids.push_back(c->ID()->getText());
        for (auto &nm : ids)
        {
            VarInfo v;
            findVar(nm, v);
            comment("Line " + to_string(c->getStart()->getLine()) + ": println(" + nm + ")");
            emit("PUSH EAX");
            if (v.isGlobal)
                emit("MOV EAX, [" + nm + "]");
            else
                emit("MOV EAX, [" + ebpOff(v.offset) + "]");
            emit("CALL OUTDEC");
            emit("POP EAX");
        }
        return nullptr;
    }
    if (c->RETURN())
    {
        genExpression(c->expression());
        emit("JMP " + curFunc + "_exit");
        return nullptr;
    }

    /*
    // PHASE 2 IF/WHILE/FOR COMMENTED OUT
    */

    if (!c->expression_statement().empty())
        genExprStmt(c->expression_statement(0));
    return nullptr;
}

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
    {
        genAssign(e->variable(), e->expression(0));
    }
    else if (e->COMPOUNDOP())
    {
        genCompound(e->variable(), e->COMPOUNDOP()->getText(), e->expression(0));
    }
    else if (e->COMMA())
    {
        genExpression(e->expression(0));
        genExpression(e->expression(1));
    }
    else
    {
        genLogic(e->logic_expression());
    }
}

void CodeGenVisitor::genAssign(CSubsetParser::VariableContext *l, CSubsetParser::ExpressionContext *r)
{
    VarInfo v;
    findVar(l->ID()->getText(), v);
    string n = l->ID()->getText();
    /*
    if (v.isArray && l->LTHIRD()) {
        genExpression(r); emit("PUSH EAX");
        genExpression(l->expression());
        emit("MOV EBX, 4"); emit("MUL EBX");
        if (v.isGlobal) emit("MOV ESI, EAX");
        else { emit("ADD EAX, " + to_string(-v.offset)); emit("MOV ESI, EAX"); emit("NEG ESI"); }
        emit("POP EAX");
        if (v.isGlobal) emit("MOV [" + n + "+ESI], EAX"); else emit("MOV [EBP+ESI], EAX");
    } else
    */
    {
        genExpression(r);
        if (v.isGlobal)
            emit("MOV [" + n + "], EAX");
        else
            emit("MOV [" + ebpOff(v.offset) + "], EAX");
    }
}

void CodeGenVisitor::genCompound(CSubsetParser::VariableContext *l, const string &op, CSubsetParser::ExpressionContext *r)
{
    VarInfo v;
    findVar(l->ID()->getText(), v);
    string n = l->ID()->getText(), addr;
    /*
    if (v.isArray && l->LTHIRD()) {
        genExpression(l->expression());
        emit("MOV EBX, 4"); emit("MUL EBX");
        if (v.isGlobal) emit("MOV ESI, EAX");
        else { emit("ADD EAX, " + to_string(-v.offset)); emit("MOV ESI, EAX"); emit("NEG ESI"); }
        addr = v.isGlobal ? "[" + n + "+ESI]" : "[EBP+ESI]";
        emit("PUSH ESI");
    } else
    */
    addr = v.isGlobal ? "[" + n + "]" : "[" + ebpOff(v.offset) + "]";

    emit("MOV EAX, " + addr);
    emit("PUSH EAX");
    genExpression(r);
    emit("MOV EBX, EAX");
    emit("POP EAX");
    if (op == "+=")
        emit("ADD EAX, EBX");
    else if (op == "-=")
        emit("SUB EAX, EBX");
    else if (op == "*=")
        emit("MUL EBX");
    else
    {
        emit("XOR EDX, EDX");
        emit("DIV EBX");
        if (op == "%=")
            emit("MOV EAX, EDX");
    }

    /*
    if (v.isArray && l->LTHIRD()) {
        emit("MOV EBX, EAX"); emit("POP ESI");
        emit("MOV " + addr + ", EBX"); emit("MOV EAX, EBX");
    } else
    */
    emit("MOV " + addr + ", EAX");
}

void CodeGenVisitor::genLoadVariable(CSubsetParser::VariableContext *v)
{
    VarInfo vi;
    findVar(v->ID()->getText(), vi);
    string n = v->ID()->getText();
    /*
    if (vi.isArray && v->LTHIRD()) {
        genExpression(v->expression());
        emit("MOV EBX, 4"); emit("MUL EBX");
        if (vi.isGlobal) { emit("MOV EBX, EAX"); emit("MOV EAX, [" + n + "+EBX]"); }
        else { emit("ADD EAX, " + to_string(-vi.offset)); emit("MOV ESI, EAX"); emit("NEG ESI"); emit("MOV EAX, [EBP+ESI]"); }
    } else
    */
    if (vi.isGlobal)
        emit("MOV EAX, [" + n + "]");
    else
        emit("MOV EAX, [" + ebpOff(vi.offset) + "]");
}

void CodeGenVisitor::genLogic(CSubsetParser::Logic_expressionContext *c)
{
    if (c->LOGICOP())
    {
        string op = c->LOGICOP()->getText();
        genLogic(c->logic_expression());
        string Ls = newLabel(), Le = newLabel();
        emit("TEST EAX, EAX");
        if (op == "||")
        {
            emit("JNE " + Ls);
            genAnd(c->and_expression());
            emit("JMP " + Le);
            emitLabel(Ls);
            emit("MOV EAX, 1");
        }
        else
        {
            emit("JE " + Ls);
            genAnd(c->and_expression());
            emit("JMP " + Le);
            emitLabel(Ls);
            emit("MOV EAX, 0");
        }
        emitLabel(Le);
    }
    else
    {
        genAnd(c->and_expression());
    }
}

void CodeGenVisitor::genAnd(CSubsetParser::And_expressionContext *c)
{
    if (c->LOGICOP())
    {
        genAnd(c->and_expression());
        string Ls = newLabel(), Le = newLabel();
        emit("TEST EAX, EAX");
        emit("JE " + Ls);
        genRel(c->rel_expression());
        emit("JMP " + Le);
        emitLabel(Ls);
        emit("MOV EAX, 0");
        emitLabel(Le);
    }
    else
    {
        genRel(c->rel_expression());
    }
}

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
        genSimple(c->simple_expression());
        emit("PUSH EAX");
        genRel(c->rel_expression());
        emit("POP EBX");
        emit("CMP EAX, EBX");
        emit(j + " " + Lt);
        emit("MOV EAX, 0");
        emit("JMP " + Le);
        emitLabel(Lt);
        emit("MOV EAX, 1");
        emitLabel(Le);
    }
    else
    {
        genSimple(c->simple_expression());
    }
}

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

void CodeGenVisitor::genTerm(CSubsetParser::TermContext *c)
{
    if (c->MULOP())
    {
        string op = c->MULOP()->getText();
        genUnary(c->unary_expression());
        emit("PUSH EAX");
        genTerm(c->term());
        emit("POP EBX");
        if (op == "*")
            emit("MUL EBX");
        else
        {
            emit("XOR EDX, EDX");
            emit("DIV EBX");
            if (op == "%")
                emit("MOV EAX, EDX");
        }
    }
    else
        genUnary(c->unary_expression());
}

void CodeGenVisitor::genUnary(CSubsetParser::Unary_expressionContext *c)
{
    if (c->ADDOP())
    {
        genUnary(c->unary_expression());
        if (c->ADDOP()->getText() == "-")
            emit("NEG EAX");
    }
    else if (c->NOT())
    {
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
    else if ((c->INCOP() || c->DECOP()) && c->variable())
    {
        VarInfo v;
        findVar(c->variable()->ID()->getText(), v);
        string n = c->variable()->ID()->getText(), addr;
        /*
        if (v.isArray && c->variable()->LTHIRD()) {
            genExpression(c->variable()->expression());
            emit("MOV EBX, 4"); emit("MUL EBX");
            if (v.isGlobal) emit("MOV ESI, EAX");
            else { emit("ADD EAX, " + to_string(-v.offset)); emit("MOV ESI, EAX"); emit("NEG ESI"); }
            addr = v.isGlobal ? "[" + n + "+ESI]" : "[EBP+ESI]";
        } else
        */
        addr = v.isGlobal ? "[" + n + "]" : "[" + ebpOff(v.offset) + "]";
        emit(string(c->INCOP() ? "INC" : "DEC") + " dword " + addr);
        emit("MOV EAX, " + addr);
        return;
    }
    else
        genFactor(c->factor());
}

void CodeGenVisitor::genFactor(CSubsetParser::FactorContext *c)
{
    if (c->variable() && !c->INCOP() && !c->DECOP())
    {
        genLoadVariable(c->variable());
        return;
    }
    if (c->variable() && (c->INCOP() || c->DECOP()))
    {
        VarInfo v;
        findVar(c->variable()->ID()->getText(), v);
        string n = c->variable()->ID()->getText(), addr;
        /*
        if (v.isArray && c->variable()->LTHIRD()) {
            genExpression(c->variable()->expression());
            emit("MOV EBX, 4"); emit("MUL EBX");
            if (v.isGlobal) emit("MOV ESI, EAX");
            else { emit("ADD EAX, " + to_string(-v.offset)); emit("MOV ESI, EAX"); emit("NEG ESI"); }
            addr = v.isGlobal ? "[" + n + "+ESI]" : "[EBP+ESI]";
        } else
        */
        addr = v.isGlobal ? "[" + n + "]" : "[" + ebpOff(v.offset) + "]";
        emit("PUSH dword " + addr);
        emit(string(c->INCOP() ? "INC" : "DEC") + " dword " + addr);
        emit("POP EAX");
        return;
    }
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
        emit("CALL " + c->ID()->getText());
        return;
    }
    if (c->LPAREN())
    {
        genExpression(c->expression());
        return;
    }
    if (c->CONST_INT())
    {
        emit("MOV EAX, " + c->CONST_INT()->getText());
        return;
    }
    if (c->CONST_FLOAT())
    {
        emit("MOV EAX, " + to_string((int)stod(c->CONST_FLOAT()->getText())));
        return;
    }
}