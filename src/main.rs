use std::io::{self, BufRead, BufReader, Write};
use std::net::{TcpListener, TcpStream};
use std::process::Command;
use std::time::Duration;

fn respond(mut stream: TcpStream, hostname: &str) -> io::Result<()> {
    stream.set_read_timeout(Some(Duration::from_secs(5)))?;
    let mut reader = BufReader::new(&stream);
    let mut line = String::new();
    let mut request_id = None;
    loop {
        line.clear();
        if reader.read_line(&mut line)? == 0 {
            return Ok(());
        }
        if line == "\r\n" || line == "\n" {
            break;
        }
        if let Some((name, value)) = line.split_once(':') {
            let value = value.trim();
            if name.eq_ignore_ascii_case("x-request-id")
                && (1..=64).contains(&value.len())
                && value
                    .bytes()
                    .all(|byte| byte.is_ascii_alphanumeric() || b"._-".contains(&byte))
            {
                request_id = Some(value.to_owned());
            }
        }
    }

    let output = Command::new("date")
        .args(["-u", "+%Y-%m-%dT%H:%M:%SZ"])
        .output()?;
    if !output.status.success() {
        return Err(io::Error::other("could not read UTC time"));
    }

    let timestamp = String::from_utf8_lossy(&output.stdout);
    let body = format!(
        "Hello from {hostname} ({})\nUTC time: {}\n",
        stream.local_addr()?,
        timestamp.trim()
    );
    write!(
        stream,
        "HTTP/1.1 200 OK\r\nContent-Type: text/plain; charset=utf-8\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{body}",
        body.len()
    )?;
    if let Some(request_id) = request_id {
        println!("request_id={request_id}");
    }
    Ok(())
}

fn main() -> io::Result<()> {
    let output = Command::new("hostname").output()?;
    let hostname = String::from_utf8_lossy(&output.stdout);
    let listener = TcpListener::bind("0.0.0.0:8080")?;

    for connection in listener.incoming() {
        if let Err(error) = connection.and_then(|stream| respond(stream, hostname.trim())) {
            eprintln!("{error}");
        }
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::io::Read;
    use std::thread;

    #[test]
    fn response_includes_utc_timestamp() -> io::Result<()> {
        let listener = TcpListener::bind("127.0.0.1:0")?;
        let mut client = TcpStream::connect(listener.local_addr()?)?;
        client.set_read_timeout(Some(Duration::from_secs(5)))?;
        let (server, _) = listener.accept()?;
        let before = Command::new("date").args(["-u", "+%Y-%m-%dT%H:%M:%SZ"]).output()?;
        let handler = thread::spawn(move || respond(server, "test-host"));
        client.write_all(b"GET / HTTP/1.1\r\nHost: localhost\r\n\r\n")?;
        let mut response = String::new();
        client.read_to_string(&mut response)?;
        handler.join().expect("HTTP handler panicked")?;
        let after = Command::new("date").args(["-u", "+%Y-%m-%dT%H:%M:%SZ"]).output()?;

        assert!(response.starts_with("HTTP/1.1 200 OK\r\n"));
        let (_, body) = response.split_once("\r\n\r\n").expect("HTTP body");
        assert!(body.starts_with("Hello from test-host ("));
        let timestamp = body
            .lines()
            .find_map(|line| line.strip_prefix("UTC time: "))
            .expect("UTC timestamp");
        assert!(timestamp >= String::from_utf8_lossy(&before.stdout).trim());
        assert!(timestamp <= String::from_utf8_lossy(&after.stdout).trim());
        Ok(())
    }
}
