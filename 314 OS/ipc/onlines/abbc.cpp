#include <iostream>
#include <thread>
#include <semaphore.h>

using namespace std;

sem_t semB;
sem_t semC;

void printA(int N)
{
    for (int i = 0; i < N; i++)
    {
        cout << "A" << flush;
        sem_post(&semB);
    }
}

void printB(int N)
{
    for (int i = 0; i < N; i++)
    {
        sem_wait(&semB);

        cout << "B" << flush;

        sem_post(&semC);
    }
}

void printC(int N)
{
    for (int i = 0; i < N; i++)
    {
        sem_wait(&semC);

        cout << "C" << endl;
    }
}

int main()
{
    int N;
    cin >> N;

    sem_init(&semB, 0, 0);
    sem_init(&semC, 0, 0);

    thread t1(printA, N);
    thread t2(printB, N);
    thread t3(printC, N);

    t1.join();
    t2.join();
    t3.join();

    sem_destroy(&semB);
    sem_destroy(&semC);
}
/*A must appear before B, B before C*/