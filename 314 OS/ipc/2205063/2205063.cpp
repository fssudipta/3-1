#include <bits/stdc++.h>
#include <pthread.h>
#include <semaphore.h>
#include <unistd.h>
#include <random>
#include <chrono>
#include <atomic>

/*
    compilation: g++ -pthread 2205063.cpp -o a.out
    usage:       ./a.out input.txt output.txt
*/

using namespace std;

// global parameters
int N, M;
int x, y;
int num_groups;

// timing
auto start_time = chrono::high_resolution_clock::now();

long long get_time()
{
    auto now = chrono::high_resolution_clock::now();
    return chrono::duration_cast<chrono::milliseconds>(now - start_time).count();
}

// poisson random number generator
int get_random_number()
{
    static thread_local mt19937 generator(random_device{}());
    poisson_distribution<int> distribution(5.5);
    return distribution(generator);
}

// output protection
pthread_mutex_t output_lock;

void write_output(const string &msg)
{
    pthread_mutex_lock(&output_lock);
    cout << msg << flush;
    pthread_mutex_unlock(&output_lock);
}

// challenge 1 + task 1
// typewriting stations
// each semaphore has value 1 because each station can be occupied by only
// one operative at a time
sem_t station_sem[5];

// group sync
int group_finished_count[1005];
pthread_mutex_t group_mutex[1005];
sem_t group_done_sem[1005];

// challenge 2 + task 2
/*
    master logbook:
    resource - controls access to the master logbook
    read_count_mutex - protects read_count
    read_count - number of readers currently reading
    readers - multiple readers may read simultaneously
    writers - a writer must wait until all readers leave
*/
int read_count = 0;
pthread_mutex_t read_count_mutex;
sem_t resource;

// shared simulation state
int operations_completed = 0;
atomic<bool> simulation_done(false);

// operative structure
struct Operative
{
    int id, group, station;
    bool is_leader;
};

vector<Operative> ops;

// task 2
// staff reader thread
void *staff_reader(void *arg)
{
    int staff_id = *((int *)arg);
    while (!simulation_done.load())
    {
        // random interval between successive logbook readings
        int delay = (get_random_number() % 12) + 4;
        usleep(delay * 1000);
        if (simulation_done.load())
            break;
        // reader entry section
        // first reader acquired resource
        // additional readers can enter simultaneously
        pthread_mutex_lock(&read_count_mutex);
        read_count++;
        if (read_count == 1)
            sem_wait(&resource);
        pthread_mutex_unlock(&read_count_mutex);

        // read the master logbook
        write_output(
            "Intelligence Staff " + to_string(staff_id) + " began reviewing logbook at time " + to_string(get_time()) + ". Operations completed = " + to_string(operations_completed) + "\n");

        // simulate reading time
        usleep(2 * 1000);

        // reader exit section
        pthread_mutex_lock(&read_count_mutex);
        read_count--;
        if (read_count == 0)
            sem_post(&resource);
        pthread_mutex_unlock(&read_count_mutex);
    }
    return NULL;
}

// operative thread

void *operative_func(void *arg)
{
    Operative *op = (Operative *)arg;
    int arrival_delay = (get_random_number() % 18) + 1;
    usleep(arrival_delay * 1000);

    // task 1 starts here
    // operative arrives at assigned station
    write_output("Operative " + to_string(op->id) + " has arrived at typewriting station at time " + to_string(get_time()) + "\n");

    // wait for the assigned typewriting station
    sem_wait(&station_sem[op->station]);

    // document recreation
    usleep(x * 1000);
    write_output("Operative " + to_string(op->id) + " has completed document recreation at time " + to_string(get_time()) + "\n");

    // release station
    sem_post(&station_sem[op->station]);
    // task 1 ends here

    // notify the group that this operative has completed doc recreation
    pthread_mutex_lock(&group_mutex[op->group]);
    group_finished_count[op->group]++;

    bool all_done = (group_finished_count[op->group] == M);
    pthread_mutex_unlock(&group_mutex[op->group]);

    // if all members of the group have finished, wake the group leader.

    if (all_done)
    {
        write_output("Unit " + to_string(op->group) + " has completed document recreation phase at time " + to_string(get_time()) + "\n");
        sem_post(&group_done_sem[op->group]);
    }

    // only the highest id operative in each group is leader
    if (!op->is_leader)
        return NULL;

    // leader waits for every member of the group
    sem_wait(&group_done_sem[op->group]);

    // task 2 starts here
    // writer entry: writer waits until no reader is currently accessing the master logbook
    sem_wait(&resource);

    // logbook entry
    usleep(y * 1000);
    operations_completed++;

    write_output("Unit " + to_string(op->group) + " has completed intelligence distribution at time " + to_string(get_time()) + "\n");

    // writer exit
    sem_post(&resource);
    // task 2 ends here
    return NULL;
}

int main(int argc, char *argv[])
{
    if (argc != 3)
    {
        cerr << "Usage: " << argv[0] << " <input_file> <output_file>\n";
        return 1;
    }

    // open input and output files
    ifstream infile(argv[1]);
    ofstream outfile(argv[2]);

    if (!infile)
    {
        cerr << "Error: Could not open input file.\n";
        return 1;
    }
    if (!outfile)
    {
        cerr << "Error: Could not open output file. \n";
        return 1;
    }

    // redirect stdin and stdout
    streambuf *cin_buf = cin.rdbuf();
    streambuf *cout_buf = cout.rdbuf();

    cin.rdbuf(infile.rdbuf());
    cout.rdbuf(outfile.rdbuf());

    // read input
    cin >> N >> M;
    cin >> x >> y;

    if (N <= 0 || M <= 0 || N % M != 0)
    {
        cerr << "Invalid input.\n";
        return 1;
    }
    num_groups = N / M;

    // init sync primitives
    pthread_mutex_init(&output_lock, NULL);
    pthread_mutex_init(&read_count_mutex, NULL);

    // four typewriting stations
    for (int i = 1; i <= 4; i++)
    {
        sem_init(&station_sem[i], 0, 1);
    }

    // init group sync
    for (int g = 1; g <= num_groups; g++)
    {
        group_finished_count[g] = 0;
        pthread_mutex_init(&group_mutex[g], NULL);
        sem_init(&group_done_sem[g], 0, 0);
    }

    // master logbook starts available
    sem_init(&resource, 0, 1);
    ops.resize(N + 1);

    for (int i = 1; i <= N; i++)
    {
        ops[i].id = i;
        // group formation: 1..M group 1. M+1..2M group 2
        ops[i].group = (i - 1) / M + 1;

        // station assignment:station =(ID mod 4)+1
        ops[i].station = (i % 4) + 1;

        // highest id in each group is the leader
        ops[i].is_leader = (i % M == 0);
    }

    // reset timing
    start_time = chrono::high_resolution_clock::now();

    // create staff readers
    pthread_t staff1, staff2;
    int id1 = 1, id2 = 2;

    pthread_create(&staff1, NULL, staff_reader, &id1);
    pthread_create(&staff2, NULL, staff_reader, &id2);

    // create all op threads simultaneously

    vector<pthread_t> threads(N + 1);
    for (int i = 1; i <= N; i++)
    {
        pthread_create(&threads[i], NULL, operative_func, &ops[i]);
    }

    // wait for all ops
    for (int i = 1; i <= N; i++)
    {
        pthread_join(threads[i], NULL);
    }

    usleep(40 * 1000);
    simulation_done.store(true);

    // staff may currently be sleeping, so wait long enough for them to notice the termination flag

    pthread_join(staff1, NULL);
    pthread_join(staff2, NULL);

    // restore standard streams
    cin.rdbuf(cin_buf);
    cout.rdbuf(cout_buf);
    // destroy sync primitives
    pthread_mutex_destroy(&output_lock);
    pthread_mutex_destroy(&read_count_mutex);

    for (int i = 1; i <= 4; i++)
    {
        sem_destroy(&station_sem[i]);
    }

    for (int g = 1; g <= num_groups; g++)
    {
        pthread_mutex_destroy(&group_mutex[g]);
        sem_destroy(&group_done_sem[g]);
    }

    sem_destroy(&resource);
    return 0;
}