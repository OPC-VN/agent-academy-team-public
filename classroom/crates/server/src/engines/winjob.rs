#![allow(unsafe_code)]

use std::{
    io,
    mem::{size_of, zeroed},
    os::windows::io::{AsRawHandle, FromRawHandle, OwnedHandle},
    ptr,
};
use tokio::process::Child;
use windows_sys::Win32::{
    Foundation::{ERROR_NO_MORE_FILES, HANDLE, INVALID_HANDLE_VALUE},
    System::{
        Diagnostics::ToolHelp::{
            CreateToolhelp32Snapshot, Thread32First, Thread32Next, TH32CS_SNAPTHREAD, THREADENTRY32,
        },
        JobObjects::{
            AssignProcessToJobObject, CreateJobObjectW, JobObjectExtendedLimitInformation,
            SetInformationJobObject, JOBOBJECT_EXTENDED_LIMIT_INFORMATION,
            JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE,
        },
        Threading::{OpenThread, ResumeThread, THREAD_SUSPEND_RESUME},
    },
};

pub(super) struct Job(OwnedHandle);

impl Job {
    pub(super) fn new() -> io::Result<Self> {
        // SAFETY: no security descriptor or name is supplied. A successful call owns a new handle.
        let raw = unsafe { CreateJobObjectW(ptr::null(), ptr::null()) };
        let handle = own(raw)?;
        // SAFETY: this Win32 data structure is valid when initialized with zeros.
        let mut info: JOBOBJECT_EXTENDED_LIMIT_INFORMATION = unsafe { zeroed() };
        info.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;
        // SAFETY: the live handle and correctly sized structure remain valid for the call.
        if unsafe {
            SetInformationJobObject(
                raw,
                JobObjectExtendedLimitInformation,
                ptr::from_ref(&info).cast(),
                size_of::<JOBOBJECT_EXTENDED_LIMIT_INFORMATION>() as u32,
            )
        } == 0
        {
            return Err(io::Error::last_os_error());
        }
        Ok(Self(handle))
    }

    pub(super) fn attach_and_resume(&self, child: &Child) -> io::Result<()> {
        let handle = child
            .raw_handle()
            .ok_or_else(|| io::Error::other("missing child handle"))?;
        let pid = child
            .id()
            .ok_or_else(|| io::Error::other("missing child pid"))?;
        // SAFETY: both handles are live for this call. The caller spawned the child suspended.
        if unsafe { AssignProcessToJobObject(self.0.as_raw_handle(), handle) } == 0 {
            return Err(io::Error::last_os_error());
        }

        let thread = primary_thread(pid)?;
        // SAFETY: the thread handle belongs to the job-owned suspended child.
        let previous = unsafe { ResumeThread(thread.as_raw_handle()) };
        match previous {
            1 => Ok(()),
            u32::MAX => Err(io::Error::last_os_error()),
            _ => Err(io::Error::other("unexpected primary thread suspend count")),
        }
    }
}

fn own(raw: HANDLE) -> io::Result<OwnedHandle> {
    if raw.is_null() || raw == INVALID_HANDLE_VALUE {
        Err(io::Error::last_os_error())
    } else {
        // SAFETY: all callers transfer an owned, successful Win32 handle.
        Ok(unsafe { OwnedHandle::from_raw_handle(raw) })
    }
}

fn primary_thread(pid: u32) -> io::Result<OwnedHandle> {
    // SAFETY: the flags request only thread metadata and this call returns an owned snapshot.
    let snapshot = own(unsafe { CreateToolhelp32Snapshot(TH32CS_SNAPTHREAD, 0) })?;
    // SAFETY: zero initializes the structure. Win32 requires dwSize before accessing it.
    let mut entry: THREADENTRY32 = unsafe { zeroed() };
    entry.dwSize = size_of::<THREADENTRY32>() as u32;
    // SAFETY: the snapshot and entry are valid for each enumeration call.
    let mut present = unsafe { Thread32First(snapshot.as_raw_handle(), &mut entry) };
    while present != 0 {
        if entry.th32OwnerProcessID == pid {
            // SAFETY: the selected entry belongs to the fresh, job-owned suspended child.
            return own(unsafe { OpenThread(THREAD_SUSPEND_RESUME, 0, entry.th32ThreadID) });
        }
        entry.dwSize = size_of::<THREADENTRY32>() as u32;
        // SAFETY: the snapshot and reinitialized entry remain valid.
        present = unsafe { Thread32Next(snapshot.as_raw_handle(), &mut entry) };
    }
    let error = io::Error::last_os_error();
    if error.raw_os_error() == Some(ERROR_NO_MORE_FILES as i32) {
        Err(io::Error::new(
            io::ErrorKind::NotFound,
            "child primary thread",
        ))
    } else {
        Err(error)
    }
}
#[cfg(debug_assertions)]
pub struct ProcessWitness(OwnedHandle);

#[cfg(debug_assertions)]
impl ProcessWitness {
    pub fn open(pid: u32) -> io::Result<Self> {
        use windows_sys::Win32::System::Threading::{OpenProcess, PROCESS_SYNCHRONIZE};
        // SAFETY: requests only wait access for a known test process, returning an owned handle.
        own(unsafe { OpenProcess(PROCESS_SYNCHRONIZE, 0, pid) }).map(Self)
    }

    pub fn exited(&self) -> io::Result<bool> {
        use windows_sys::Win32::{
            Foundation::{WAIT_OBJECT_0, WAIT_TIMEOUT},
            System::Threading::WaitForSingleObject,
        };
        // SAFETY: the process handle is live. A zero timeout checks the current state without blocking.
        match unsafe { WaitForSingleObject(self.0.as_raw_handle(), 0) } {
            WAIT_OBJECT_0 => Ok(true),
            WAIT_TIMEOUT => Ok(false),
            _ => Err(io::Error::last_os_error()),
        }
    }
}
