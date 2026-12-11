use std::process::ExitCode;

mod cli;

#[cfg(all(windows, debug_assertions))]
mod sleeper;

fn main() -> ExitCode {
    let args: Vec<_> = std::env::args_os().skip(1).collect();
    #[cfg(all(windows, debug_assertions))]
    if args
        .first()
        .is_some_and(|x| x == "__sleeper" || x == "__sleeper_grandchild")
    {
        return match sleeper::run(&args) {
            Ok(()) => ExitCode::SUCCESS,
            Err(error) => {
                eprintln!("test process failed: {error}");
                ExitCode::FAILURE
            }
        };
    }
    if args.first().is_some_and(|arg| arg == "check-schemas") {
        return cli::run(&args[1..]);
    }
    if args.first().is_some_and(|arg| arg == "serve") {
        return academy_classroom::serve::run(&args[1..]);
    }
    if args.len() == 1 && args[0] == "--version" {
        println!(
            "academy-classroom {} ({})",
            env!("CARGO_PKG_VERSION"),
            classroom_core::API_VERSION
        );
        ExitCode::SUCCESS
    } else {
        eprintln!("Usage: academy-classroom <serve | check-schemas | --version>");
        ExitCode::from(2)
    }
}
