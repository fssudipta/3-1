.MODEL SMALL
.STACK 100H
.DATA
.CODE

MAIN PROC
    MOV AX, 3
    MOV BX, 5
    ADD AX, BX 
    
    ;print the result of addition
    ADD AL, 30H
    MOV DL, AL      ; DOS fn 2 requires character in DL
    MOV AH, 2       ; print character
    INT 21H
    
    ;print newline
    MOV DL, 13      ; 13 is the carriage return
    MOV AH, 2
    INT 21H
    MOV DL, 10      ; 10 is line feed
    MOV AH. 2
    INT 21H
    
    ;subtraction
    MOV AX, 3
    MOV BX, 5
    SUB AX, BX   
    
    ;comparison
    CMP AX, 0
    JGE POSITIVE
    
    ;the num is negative ig?
    MOV DL, '-'
    MOV AH, 2
    INT 21H
    NEG AX ;negate AX to make it positive
  
POSITIVE:
    ;print the result of sub
    ADD AL, 30H
    MOV DL, AL
    MOV AH, 2
    INT 21H
    
    ;interrupt to exit
    MOV AH, 4CH
    INT 21H
MAIN ENDP
END MAIN