/*
Run three threads.
a. Thread1 prints ‘A’ in an infinite loop
b. Thread2 prints ‘B’ in an infinite loop
c. Thread3 prints ‘C’ in an infinite loop
Now, these three threads should run independently. When at least one A, at least one B, and at
least one C have been printed in a line, a new line is printed. Continue printing until N lines have
been printed.
Input format: <Number of iterations>
Input: N = 3
Output:

BAC [Line 1]
BABBBAC [Line 2]
CCCACACACAAAAB [Line 3]
Note that the letters in a line can appear in any order.
Implement this using semaphore only. [Hint: Only one semaphore lock will suffice for this code.]
Create a file <student_id>.cpp and submit it.

*/

#include <iostream>
#include <thread>
#include <semaphore.h>

using namespace std;

sem_t lock;
int N, lines=0;
bool hasA=false, hasB=false, hasC=false;

void printA()
{
    while (true)
    {
        sem_wait(&lock);
        if(lines>=N)
        {
            sem_post(&lock);
            return;
        }
        cout<<"A"<<flush;
        hasA=true;
        if(hasA && hasB && hasC)
        {
            cout<<endl;
            lines++;
            hasA=hasB=hasC=false;
        }
        sem_post(&lock);
    }
}

void printB()
{
    while (true)
    {
        sem_wait(&lock);
        if(lines>=N)
        {
            sem_post(&lock);
            return;
        }
        cout<<"B"<<flush;
        hasB=true;
        if(hasA && hasB && hasC)
        {
            cout<<endl;
            lines++;
            hasA=hasB=hasC=false;
        }
        sem_post(&lock);
    }
}

void printC()
{
    while (true)
    {
        sem_wait(&lock);
        if(lines>=N)
        {
            sem_post(&lock);
            return;
        }
        cout<<"C"<<flush;
        hasC=true;
        if(hasA && hasB && hasC)
        {
            cout<<endl;
            lines++;
            hasA=hasB=hasC=false;
        }
        sem_post(&lock);
    }
}

int main()
{
    cin>>N;
    sem_init(&lock, 0, 1);
    thread t1(printA);
    thread t2(printB);
    thread t3(printC);
    t1.join();
    t2.join();
    t3.join();
    sem_destroy(&lock);
    return 0;
}