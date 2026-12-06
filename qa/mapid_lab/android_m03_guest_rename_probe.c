/* Check the actual Android shared filesystem, not a Linux host imitation.
 * Dedicated shell probe: empty directories only, no apps, maps, saves or data.
 */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/stat.h>
#include <unistd.h>

typedef int (*rename_fn)(int, const char *, int, const char *, unsigned int);
enum { NO_REPLACE = 1u };

int main(void) {
    rename_fn rename_no_replace = (rename_fn)dlsym(RTLD_DEFAULT, "renameat2");
    if (!rename_no_replace) {
        puts("M03_ANDROID_SHARED_RENAME_UNAVAILABLE reason=libc_symbol");
        return 2;
    }
    char root[] = "/storage/emulated/0/Download/.m03-rename-probe-XXXXXX";
    if (!mkdtemp(root) || chdir(root) != 0) {
        perror("cannot create owned probe");
        return 3;
    }
    int rc = 3;
    if (mkdir("first", 0700) || mkdir("existing", 0700)) {
        perror("cannot create probe directories");
        goto cleanup;
    }
    errno = 0;
    if (rename_no_replace(AT_FDCWD, "first", AT_FDCWD, "existing", NO_REPLACE) != -1 || errno != EEXIST) {
        printf("M03_ANDROID_SHARED_RENAME_UNAVAILABLE collision_errno=%d\n", errno);
        rc = 2;
        goto cleanup;
    }
    if (rename_no_replace(AT_FDCWD, "first", AT_FDCWD, "moved", NO_REPLACE)) {
        printf("M03_ANDROID_SHARED_RENAME_UNAVAILABLE move_errno=%d\n", errno);
        rc = 2;
        goto cleanup;
    }
    struct stat st;
    if (lstat("moved", &st) || !S_ISDIR(st.st_mode) || lstat("first", &st) != -1 || errno != ENOENT) {
        puts("M03_ANDROID_SHARED_RENAME_UNAVAILABLE reason=destination_postcondition");
        rc = 2;
        goto cleanup;
    }
    rc = 0;
cleanup:
    rmdir("first");
    rmdir("existing");
    rmdir("moved");
    if (chdir("/") || rmdir(root)) {
        perror("owned probe cleanup failed");
        return 4;
    }
    if (rc == 0) puts("M03_ANDROID_SHARED_RENAME_OK libc=true collision_refused=true same_parent=true");
    return rc;
}
