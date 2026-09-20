#include <iostream>
#include <thread>
#include <semaphore.h>

using namespace std;

sem_t semB;
sem_t semC;
int N;

void printA()
{
    for (int i = 0; i < N; i++)
    {
        cout << "A" << flush;
        sem_post(&semB);
    }
}

void printB()
{
    for (int i = 0; i < N; i++)
    {
        sem_wait(&semB);

        cout << "B" << flush;

        sem_post(&semC);
    }
}

void printC()
{
    for (int i = 0; i < N; i++)
    {
        sem_wait(&semC);

        cout << "C" << endl;
    }
}

int main()
{
    cin >> N;

    sem_init(&semB, 0, 0);
    sem_init(&semC, 0, 0);

    thread t1(printA);
    thread t2(printB);
    thread t3(printC);

    t1.join();
    t2.join();
    t3.join();

    sem_destroy(&semB);
    sem_destroy(&semC);
}