#include <iostream>
#include <pthread.h>
#include <semaphore.h>
#include <unistd.h>
#include <cstdlib>
#include <ctime>

using namespace std;

sem_t lock;

int N;
int currentIteration = 1;

int p_count = 0;
int q_count = 0;
int r_count = 0;

int finished = 0;

bool done = false;

// Thread 1
void* printP(void* arg)
{
    while (!done)
    {
        sem_wait(&lock);

        if (done)
        {
            sem_post(&lock);
            break;
        }

        // P has not printed enough for this iteration
        if (p_count < currentIteration)
        {
            cout << "p" << flush;
            p_count++;
        }

        // Check whether all three have completed
        if (p_count == currentIteration &&
            q_count == currentIteration &&
            r_count == currentIteration)
        {
            cout << " [iteration " << currentIteration << "]" << endl;

            currentIteration++;

            p_count = 0;
            q_count = 0;
            r_count = 0;

            finished++;

            if (currentIteration > N)
                done = true;
        }

        sem_post(&lock);

        // Gives other threads a chance to run
        usleep(rand() % 1000);
    }

    return NULL;
}

// Thread 2
void* printQ(void* arg)
{
    while (!done)
    {
        sem_wait(&lock);

        if (done)
        {
            sem_post(&lock);
            break;
        }

        if (q_count < currentIteration)
        {
            cout << "q" << flush;
            q_count++;
        }

        if (p_count == currentIteration &&
            q_count == currentIteration &&
            r_count == currentIteration)
        {
            cout << " [iteration " << currentIteration << "]" << endl;

            currentIteration++;

            p_count = 0;
            q_count = 0;
            r_count = 0;

            finished++;

            if (currentIteration > N)
                done = true;
        }

        sem_post(&lock);

        usleep(rand() % 1000);
    }

    return NULL;
}

// Thread 3
void* printR(void* arg)
{
    while (!done)
    {
        sem_wait(&lock);

        if (done)
        {
            sem_post(&lock);
            break;
        }

        if (r_count < currentIteration)
        {
            cout << "r" << flush;
            r_count++;
        }

        if (p_count == currentIteration &&
            q_count == currentIteration &&
            r_count == currentIteration)
        {
            cout << " [iteration " << currentIteration << "]" << endl;

            currentIteration++;

            p_count = 0;
            q_count = 0;
            r_count = 0;

            finished++;

            if (currentIteration > N)
                done = true;
        }

        sem_post(&lock);

        usleep(rand() % 1000);
    }

    return NULL;
}

int main()
{
    cout << "Enter iteration count: ";
    cin >> N;

    srand(time(NULL));

    // One semaphore, initialized to 1
    sem_init(&lock, 0, 1);

    pthread_t t1, t2, t3;

    pthread_create(&t1, NULL, printP, NULL);
    pthread_create(&t2, NULL, printQ, NULL);
    pthread_create(&t3, NULL, printR, NULL);

    pthread_join(t1, NULL);
    pthread_join(t2, NULL);
    pthread_join(t3, NULL);

    sem_destroy(&lock);

    return 0;
}

/*
Run three threads.
a. Thread1 prints ‘p’ in an infinite loop
b. Thread2 prints ‘q’ in an infinite loop
c. Thread3 prints ‘r’ in an infinite loop
Now, these three threads should run in a way that at each iteration, ‘p’, ‘q’ and ‘r’ all three are
printed before moving on to the next iteration and the number of each letter to be printed at
each iteration increases with the iteration count . So, the output may look like. *

pqr [iteration 1]
qqpprr [iteration 2]
pppqqqrrr [iteration 3]

....

Implement this using semaphore only. Take iteration count as input.
Hint: Only one semaphore lock will suffice for this code.
Create a file <student_id>.cpp and submit it.
*If you can generate the following output correctly, you will get 8/10. If you can implement it with
randomness, you will get 10 points.

pqr [iteration 1]
ppqqrr [iteration 2]
pppqqqrrr [iteration 3]
*/