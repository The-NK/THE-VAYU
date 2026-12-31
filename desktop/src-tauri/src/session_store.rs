//! Keeps the desktop session token for this Windows user.
//! The pairing key is never written. The token is protected with DPAPI.

use std::fs;
use std::path::{Path, PathBuf};

const MAX_TOKEN: usize = 512;
const FILE_NAME: &str = "session.dpapi";
const TMP_NAME: &str = "session.dpapi.tmp";

pub fn store_path(dir: &Path) -> PathBuf {
    dir.join(FILE_NAME)
}

fn tmp_path(dir: &Path) -> PathBuf {
    dir.join(TMP_NAME)
}

pub fn valid_token(token: &str) -> bool {
    let len = token.len();
    (16..=MAX_TOKEN).contains(&len) && token.bytes().all(|b| b.is_ascii_graphic())
}

fn read_token(path: &Path) -> Result<String, String> {
    let protected = fs::read(path).map_err(|e| e.to_string())?;
    let plain = unprotect(&protected)?;
    let token = String::from_utf8(plain).map_err(|_| "session token unreadable".to_string())?;
    if !valid_token(&token) {
        return Err("session token rejected".into());
    }
    Ok(token)
}

fn remove_if_present(path: &Path) -> Result<(), String> {
    if path.exists() {
        fs::remove_file(path).map_err(|e| e.to_string())?;
    }
    Ok(())
}

pub fn save(dir: &Path, token: &str) -> Result<(), String> {
    if !valid_token(token) {
        return Err("session token rejected".into());
    }
    fs::create_dir_all(dir).map_err(|e| e.to_string())?;
    let protected = protect(token.as_bytes())?;
    let path = store_path(dir);
    let tmp = tmp_path(dir);
    fs::write(&tmp, protected).map_err(|e| e.to_string())?;
    fs::rename(&tmp, &path).map_err(|e| e.to_string())?;
    Ok(())
}

pub fn load(dir: &Path) -> Result<Option<String>, String> {
    let path = store_path(dir);
    let tmp = tmp_path(dir);
    if path.exists() {
        match read_token(&path) {
            Ok(token) => {
                let _ = remove_if_present(&tmp);
                return Ok(Some(token));
            }
            Err(_) => {
                // A damaged committed file must not keep failing every restart.
                let _ = remove_if_present(&path);
            }
        }
    }
    // Crash after the temp write and before rename: finish the first save.
    if tmp.exists() {
        match read_token(&tmp) {
            Ok(token) => {
                fs::rename(&tmp, &path).map_err(|e| e.to_string())?;
                return Ok(Some(token));
            }
            Err(_) => {
                let _ = remove_if_present(&tmp);
            }
        }
    }
    Ok(None)
}

pub fn clear(dir: &Path) -> Result<(), String> {
    remove_if_present(&store_path(dir))?;
    remove_if_present(&tmp_path(dir))?;
    Ok(())
}

#[cfg(windows)]
fn protect(plain: &[u8]) -> Result<Vec<u8>, String> {
    use windows::Win32::Foundation::{LocalFree, HLOCAL};
    use windows::Win32::Security::Cryptography::{
        CryptProtectData, CRYPTPROTECT_UI_FORBIDDEN, CRYPT_INTEGER_BLOB,
    };

    let input = CRYPT_INTEGER_BLOB {
        cbData: plain.len() as u32,
        pbData: plain.as_ptr() as *mut u8,
    };
    let mut output = CRYPT_INTEGER_BLOB::default();
    unsafe {
        CryptProtectData(
            &input,
            windows::core::w!("Vayu desktop session"),
            None,
            None,
            None,
            CRYPTPROTECT_UI_FORBIDDEN,
            &mut output,
        )
        .map_err(|e| e.to_string())?;
        let bytes = std::slice::from_raw_parts(output.pbData, output.cbData as usize).to_vec();
        let _ = LocalFree(Some(HLOCAL(output.pbData as *mut _)));
        Ok(bytes)
    }
}

#[cfg(windows)]
fn unprotect(protected: &[u8]) -> Result<Vec<u8>, String> {
    use windows::Win32::Foundation::{LocalFree, HLOCAL};
    use windows::Win32::Security::Cryptography::{
        CryptUnprotectData, CRYPTPROTECT_UI_FORBIDDEN, CRYPT_INTEGER_BLOB,
    };

    let input = CRYPT_INTEGER_BLOB {
        cbData: protected.len() as u32,
        pbData: protected.as_ptr() as *mut u8,
    };
    let mut output = CRYPT_INTEGER_BLOB::default();
    unsafe {
        CryptUnprotectData(
            &input,
            None,
            None,
            None,
            None,
            CRYPTPROTECT_UI_FORBIDDEN,
            &mut output,
        )
        .map_err(|e| e.to_string())?;
        let bytes = std::slice::from_raw_parts(output.pbData, output.cbData as usize).to_vec();
        let _ = LocalFree(Some(HLOCAL(output.pbData as *mut _)));
        Ok(bytes)
    }
}

#[cfg(not(windows))]
fn protect(_plain: &[u8]) -> Result<Vec<u8>, String> {
    Err("session store is available on Windows".into())
}

#[cfg(not(windows))]
fn unprotect(_protected: &[u8]) -> Result<Vec<u8>, String> {
    Err("session store is available on Windows".into())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn scratch(name: &str) -> PathBuf {
        let dir = std::env::temp_dir().join(format!("vayu-session-{name}-{}", std::process::id()));
        let _ = fs::remove_dir_all(&dir);
        dir
    }

    #[test]
    fn rejects_short_or_spaced_tokens() {
        assert!(!valid_token("short"));
        assert!(!valid_token("token with spaces and more"));
        assert!(valid_token("abcdefghijklmnop"));
    }

    #[cfg(windows)]
    #[test]
    fn stores_ciphertext_and_round_trips() {
        let dir = scratch("round");
        let token = "session-token-value-01";
        save(&dir, token).unwrap();
        let raw = fs::read(store_path(&dir)).unwrap();
        assert!(!raw.windows(token.len()).any(|window| window == token.as_bytes()));
        assert_eq!(load(&dir).unwrap().as_deref(), Some(token));
        clear(&dir).unwrap();
        assert_eq!(load(&dir).unwrap(), None);
        let _ = fs::remove_dir_all(&dir);
    }

    #[cfg(windows)]
    #[test]
    fn later_save_replaces_the_previous_session() {
        let dir = scratch("replace");
        save(&dir, "session-token-value-01").unwrap();
        save(&dir, "session-token-value-02").unwrap();
        assert_eq!(load(&dir).unwrap().as_deref(), Some("session-token-value-02"));
        let _ = fs::remove_dir_all(&dir);
    }

    #[cfg(windows)]
    #[test]
    fn unreadable_session_is_cleared_instead_of_failing_restart() {
        let dir = scratch("corrupt");
        fs::create_dir_all(&dir).unwrap();
        fs::write(store_path(&dir), b"not-a-dpapi-blob").unwrap();
        assert_eq!(load(&dir).unwrap(), None);
        assert!(!store_path(&dir).exists());
        let _ = fs::remove_dir_all(&dir);
    }

    #[cfg(windows)]
    #[test]
    fn leftover_temp_write_finishes_when_the_committed_file_is_missing() {
        let dir = scratch("tmp");
        let token = "session-token-value-03";
        save(&dir, token).unwrap();
        fs::rename(store_path(&dir), tmp_path(&dir)).unwrap();
        assert!(!store_path(&dir).exists());
        assert_eq!(load(&dir).unwrap().as_deref(), Some(token));
        assert!(store_path(&dir).exists());
        assert!(!tmp_path(&dir).exists());
        let _ = fs::remove_dir_all(&dir);
    }
}
