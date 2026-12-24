fn main() {
    println!("cargo:rerun-if-changed=assets/branding/padmimic.res");
    if std::env::var("CARGO_CFG_TARGET_ENV").as_deref() == Ok("msvc") {
        let resource = std::path::Path::new(&std::env::var_os("CARGO_MANIFEST_DIR").unwrap())
            .join("assets/branding/padmimic.res");
        println!("cargo:rustc-link-arg-bin=padmimic={}", resource.display());
        // Loading a profile takes over 512 KB of stack (8 sets, built in place); Windows gives the window thread 1 MB.
        println!("cargo:rustc-link-arg-bins=/STACK:8388608");
    }
}
