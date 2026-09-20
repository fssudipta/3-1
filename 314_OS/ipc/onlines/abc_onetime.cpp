#include <bits/stdc++.h>
#include <thread>
#include <semaphore.h>

using namespace std;

sem_t sema, semb, semc;
int main()
{
    int n;
    cin >> n;
    sem_init(&sema, 0, 0);
    sem_init(&semb, 0, 0);
    sem_init(&semc, 0, 0);
    thread A([&](){
        for (int i = 0; i < n; i++)
        {
            sem_wait(&sema);
            cout << "A" << flush;
        }
    });
    thread B([&](){
        for (int i = 0; i < n; i++)
        {
            sem_wait(&semb);
            cout << "B" << flush;
        }
    });
    thread C([&](){
        for (int i = 0; i < n; i++)
        {
            sem_wait(&semc);
            cout << "C" << flush;
        }
    });

    for(int i=0; i<n; i++)
    {
        sem_post(&sema);
        sem_post(&semb);
        sem_post(&semc);
    }
    A.join();
    B.join();
    C.join();

    sem_destroy(&sema);
    sem_destroy(&semb);
    sem_destroy(&semc);
}