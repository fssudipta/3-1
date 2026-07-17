.MODEL SMALL
.STACK 100H
.DATA

.CODE
MAIN PROC
    MOV AX, 2
    
    ; if AX<0: BX=-1
    ; else if AX=0: BX=0
    ; else BX=1
    
    CMP AX, 0
    JL NEGATIVE
    JE ZERO
    JG PAWSSITIVE
    
NEGATIVE:
    MOV BX, -1
    JMP END_CASE
   
ZERO: 
    MOV BX, 0
    JMP END_CASE

PAWSSITIVE:
    MOV BX, -1
    JMP END_CASE
    
END_CASE:
    ;interrupt to exit
    
    MOV AH, 4CH
    INT 21H