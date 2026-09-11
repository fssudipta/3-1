#ifndef MSGBUF_H
#define MSGBUF_H

struct msg_buffer
{
    int len;
    char data[32];
};

#endif