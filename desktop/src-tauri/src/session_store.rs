//! Keeps the desktop session token for this Windows user.
//! The pairing key is never written. The token is protected with DPAPI.

use std::fs;
use std::path::{Path, PathBuf};

const MAX_TOKEN: usize = 512;
const FILE_NAME: &str = "session.dpapi";

pub fn store_path(dir: &Path) -> PathBuf {
    dir.join(FILE_NAME)
}

pub fn valid_token(token: &str) -> bool {
    let len = token.len();
    (16..=MAX_TOKEN).contains(&len) && token.bytes().all(|b| b.is_ascii_graphic())
}

pub fn save(dir: &Path, token: &str) -> Result<(), String> {
    if !valid_token(token) {
        return Err("session token rejected".into());
    }
    fs::create_dir_all(dir).map_err(|e| e.to_string())?;
    let protected = protect(token.as_bytes())?;
    let path = store_path(dir);
    let tmp = dir.join("session.dpapi.tmp");
    fs::write(&tmp, protected).map_err(|e| e.to_string())?;
    fs::rename(&tmp, &path).map_err(|e| e.to_string())?;
    Ok(())
}

pub fn load(dir: &Path) -> Result<Option<String>, String> {
    let path = store_path(dir);
    if !path.exists() {
        return Ok(None);
    }
    let protected = fs::read(&path).map_err(|e| e.to_string())?;
    let plain = unprotect(&protected)?;
    let token = String::from_utf8(plain).map_err(|_| "session token unreadable".to_string())?;
    if !valid_token(&token) {
        let _ = clear(dir);
        return Ok(None);
    }
    Ok(Some(token))
}

pub fn clear(dir: &Path) -> Result<(), String> {
    let path = store_path(dir);
    if path.exists() {
        fs::remove_file(path).map_err(|e| e.to_string())?;
    }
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

    #[test]
    fn rejects_short_or_spaced_tokens() {
        assert!(!valid_token("short"));
        assert!(!valid_token("token with spaces and more"));
        assert!(valid_token("abcdefghijklmnop"));
    }

    #[cfg(windows)]
    #[test]
    fn stores_ciphertext_and_round_trips() {
        let dir = std::env::temp_dir().join(format!("vayu-session-{}", std::process::id()));
        let _ = fs::remove_dir_all(&dir);
        let token = "session-token-value-01";
        save(&dir, token).unwrap();
        let raw = fs::read(store_path(&dir)).unwrap();
        assert!(!raw.windows(token.len()).any(|window| window == token.as_bytes()));
        assert_eq!(load(&dir).unwrap().as_deref(), Some(token));
        clear(&dir).unwrap();
        assert_eq!(load(&dir).unwrap(), None);
        let _ = fs::remove_dir_all(&dir);
    }
}
