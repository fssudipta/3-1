/*
Run three threads.
a. Thread1 prints ‘P’ in an infinite loop
b. Thread2 prints ‘Q’ in an infinite loop
c. Thread3 prints ‘R’ in an infinite loop
Now, these three threads should run independently and should print only one letter at a time. At
each iteration, ‘P’, ‘Q’ and ‘R’ - all three letters must be printed in random order. Also the number
of each letter to be printed at each iteration equals the iteration count . So, the output may look
like.

....

Implement this using semaphore only. Take iteration count as input.
Input format: <Number of iterations>
Output:

PQR [iteration 1]
QQPRRP [iteration 2]
PQPQRQRRP [iteration 3]

Note that the letters can be printed in any order.
Create a file <student_id>.cpp and submit it.
*/

#include <iostream>
#include <thread>
#include <semaphore.h>

using namespace std;

sem_t semP;
sem_t semQ;
sem_t semR;

sem_t doneP;
sem_t doneQ;
sem_t doneR;

int N;

void printP()
{
    for (int i = 1; i <= N; i++)
    {
        for (int j = 0; j < i; j++)
        {
            sem_wait(&semP);

            cout << "P" << flush;

            sem_post(&doneP);
        }
    }
}

void printQ()
{
    for (int i = 1; i <= N; i++)
    {
        for (int j = 0; j < i; j++)
        {
            sem_wait(&semQ);

            cout << "Q" << flush;

            sem_post(&doneQ);
        }
    }
}

void printR()
{
    for (int i = 1; i <= N; i++)
    {
        for (int j = 0; j < i; j++)
        {
            sem_wait(&semR);

            cout << "R" << flush;

            sem_post(&doneR);
        }
    }
}

int main()
{
    cin >> N;

    sem_init(&semP, 0, 0);
    sem_init(&semQ, 0, 0);
    sem_init(&semR, 0, 0);

    sem_init(&doneP, 0, 0);
    sem_init(&doneQ, 0, 0);
    sem_init(&doneR, 0, 0);

    thread t1(printP);
    thread t2(printQ);
    thread t3(printR);

    for (int i = 1; i <= N; i++)
    {
        // Allow P, Q and R to print exactly i times.
        for (int j = 0; j < i; j++)
        {
            sem_post(&semP);
            sem_post(&semQ);
            sem_post(&semR);
        }

        // Wait until all three have completed this iteration.
        for (int j = 0; j < i; j++)
        {
            sem_wait(&doneP);
            sem_wait(&doneQ);
            sem_wait(&doneR);
        }

        /*
        sem_wait(&doneP);
        sem_wait(&doneQ);
        sem_wait(&doneR);
        */
    }

    t1.join();
    t2.join();
    t3.join();

    sem_destroy(&semP);
    sem_destroy(&semQ);
    sem_destroy(&semR);

    sem_destroy(&doneP);
    sem_destroy(&doneQ);
    sem_destroy(&doneR);

    return 0;
}