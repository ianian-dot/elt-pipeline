import subprocess ## control inputs and outputs 
import time 

def wait_for_postgres(host, max_retries = 5, delay_seconds = 5):
    retries = 0 ## init at 0 

    while retries < max_retries:
        try: 
            result = subprocess.run(
                ['pg_isready', '-h', host], 
                check=True, capture_output=True, text=True ## check = True to return CallProcessError if there exists
            )
            ## Ideal case
            if 'accepting connections' in result.stdout.lower():
                print('Postgres connection success!')
                return True 
        except subprocess.CalledProcessError as e:
            print(f"Error connecting to Postgres: {e}")
            retries += 1
            print(f"Retrying in {delay_seconds} seconds... attempt {retries}/{max_retries}")
            time.sleep(delay_seconds) ## after failing, wait a bit before retrying 
    
    ## Once out of retries: 
    print('Max retries reached, stopping')
    return False 


## check if postgres source db was not connected
if not wait_for_postgres(host = 'source_postgres'): 
    exit(1) ## exit the programme

## Else
print('Starting ELT script....')

## source db information
source_config = {
    'dbname': 'source_db', 
    'user': 'postgres',
    'password': 'secret', 
    'host': 'source_postgres' ## use the service name from docker-compose as the hostname 
}

## destination db information
dest_config = {
    'dbname': 'destination_db', 
    'user': 'postgres',
    'password': 'secret', 
    'host': 'destination_postgres' ## use the service name from docker-compose as the hostname 
}

## use pg_dump to dump the SOURCE DATABASE into a sql file 
dump_command = [
    'pg_dump', 
    '-h', source_config['host'],
    '-U', source_config['user'],
    '-d', source_config['dbname'],
    '-f', 'data_dump.sql', ## output into a sql file 
    '-w' ## do not prompt for password
]

## Set pgpassword as environment variable so that no password prompt is needed
subprocess_env = dict(PGPASSWORD = source_config['password'])

## Execute the dumping (generate the SQL file)
subprocess.run(dump_command, env= subprocess_env, check=True)

## Use PSQL to load dumped SQL file into destination database via another subprocess command 
load_commmand = [
    'psql', 
    '-h', dest_config['host'],
    '-U', dest_config['user'],
    '-d', dest_config['dbname'],
    '-a', '-f', 'data_dump.sql' ## execute from the file datadump.sql
    ]

## Set password again for destination database
subprocess_env_loading = dict(PGPASSWORD = dest_config['password'])

## Run the loading 
subprocess.run(load_commmand, env = subprocess_env_loading, check=True)

print('Done with ELT script =================')