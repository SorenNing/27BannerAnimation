#pragma once
#import <Foundation/Foundation.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>

/* Bounded geometry/state evidence only. Never log message text, icons or pixels.
 * The file belongs to the current SpringBoard home; no shared global settings. */
static inline void NB27Diagnostic(NSString *event,NSString *detail) {
 static unsigned count;
 if(!NSThread.isMainThread||count>=64)return;
 NSString *line=[NSString stringWithFormat:@"%.3f %@ %@\n",NSDate.date.timeIntervalSince1970,event,detail?:@""];
 NSData *bytes=[line dataUsingEncoding:NSUTF8StringEncoding];if(bytes.length>1536)return;
 NSString *path=[NSHomeDirectory() stringByAppendingPathComponent:@"Library/Caches/NB27SA.log"];
 int flags=O_WRONLY|O_CREAT|O_CLOEXEC|(count==0?O_TRUNC:O_APPEND);
 count++;
 int fd=open(path.fileSystemRepresentation,flags,0600);if(fd<0)return;
 struct stat st;
 if(fstat(fd,&st)==0&&S_ISREG(st.st_mode)&&st.st_size<8192) {
  ssize_t result=write(fd,bytes.bytes,bytes.length);(void)result;
 }
 close(fd);
}
