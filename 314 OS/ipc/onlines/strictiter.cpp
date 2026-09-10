#include <iostream>
#include <thread>
#include <semaphore.h>

using namespace std;

sem_t aSem, bSem, cSem;
sem_t doneA, doneB, doneC;

void A(int N)
{
    for (int i = 1; i <= N; i++)
    {
        for (int j = 0; j < i; j++)
        {
            sem_wait(&aSem);
            cout << "A";
        }

        sem_post(&doneA);
    }
}

void B(int N)
{
    for (int i = 1; i <= N; i++)
    {
        for (int j = 0; j < i; j++)
        {
            sem_wait(&bSem);
            cout << "B";
        }

        sem_post(&doneB);
    }
}

void C(int N)
{
    for (int i = 1; i <= N; i++)
    {
        for (int j = 0; j < i; j++)
        {
            sem_wait(&cSem);
            cout << "C";
        }

        sem_post(&doneC);
    }
}

int main()
{
    int N;
    cin >> N;

    sem_init(&aSem, 0, 0);
    sem_init(&bSem, 0, 0);
    sem_init(&cSem, 0, 0);

    sem_init(&doneA, 0, 0);
    sem_init(&doneB, 0, 0);
    sem_init(&doneC, 0, 0);

    thread t1(A, N);
    thread t2(B, N);
    thread t3(C, N);

    for (int i = 1; i <= N; i++)
    {
        for (int j = 0; j < i; j++)
        {
            sem_post(&aSem);
            sem_post(&bSem);
            sem_post(&cSem);
        }

        sem_wait(&doneA);
        sem_wait(&doneB);
        sem_wait(&doneC);

        cout << endl;
    }

    t1.join();
    t2.join();
    t3.join();

    sem_destroy(&aSem);
    sem_destroy(&bSem);
    sem_destroy(&cSem);

    sem_destroy(&doneA);
    sem_destroy(&doneB);
    sem_destroy(&doneC);
}