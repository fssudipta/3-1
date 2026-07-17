.MODEL SMALL
.STACK 100H
.DATA

.CODE

MAIN PROC  
    
    MOV DX, 0    ; DX counts the characters
    MOV AH, 1    ; read char function
    INT 21H      ; read char in AL
    
WHILE_:
    
    CMP AL, 0DH
    JE END_WHILE
    
    INC DX
    INT 21H
    JMP WHILE_
    
END_WHILE:

    MOV BL, DL  

    MOV AH, 2
    MOV DL, 0AH  ; linefeed
    INT 21H
    MOV DL, 0DH  ; carriage return
    INT 21H  
          
    MOV DL, BL
    ADD DL, 30H  ; add 30h to convert bin num to ascii text
    
    ; print the character
    MOV AH, 2
    INT 21H

    MOV AH, 4CH
    INT 21H
    
MAIN ENDP
END MAIN
