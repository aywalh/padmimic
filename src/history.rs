//! Undo / redo for the open profile. Every change counts, also loading another profile, templates and
//! resets: a snapshot is the whole profile, small enough to simply keep.

use crate::model::Profile;
use std::sync::Arc;
use std::time::{Duration, Instant};

#[derive(Clone)]
pub struct Snap {
    pub p: Arc<Profile>,
    pub saved: Arc<Profile>, // what is on disk under `path`
    pub path: String,
}

pub struct History {
    undo: Vec<Snap>,
    redo: Vec<Snap>,
    now: Snap,
    at: Instant,
}

const STEPS: usize = 100;

impl History {
    pub fn new(p: &Profile, saved: &Profile, path: &str) -> Self {
        let now = Snap { p: Arc::new(p.clone()), saved: Arc::new(saved.clone()), path: path.into() };
        History { undo: vec![], redo: vec![], now, at: Instant::now() }
    }

    /// Call every frame. `flowing` = in the middle of a drag or of typing: changes in quick succession are one step.
    pub fn track(&mut self, p: &Profile, saved: &Profile, path: &str, flowing: bool) {
        if *self.now.p != *p {
            let same_step = flowing && self.now.path == path && !self.undo.is_empty() && self.at.elapsed() < Duration::from_millis(600);
            if !same_step {
                self.undo.push(self.now.clone());
                if self.undo.len() > STEPS { self.undo.remove(0); }
            }
            self.redo.clear();
            self.now.p = Arc::new(p.clone());
            self.at = Instant::now();
        }
        if *self.now.saved != *saved { self.now.saved = Arc::new(saved.clone()) }
        if self.now.path != path { self.now.path = path.into() }
    }

    pub fn can(&self, back: bool) -> bool {
        !if back { &self.undo } else { &self.redo }.is_empty()
    }

    /// One step back (or forward again). The file on disk is not touched: within one profile, `saved` stays current.
    pub fn step(&mut self, back: bool) -> Option<Snap> {
        let (from, to) = if back { (&mut self.undo, &mut self.redo) } else { (&mut self.redo, &mut self.undo) };
        let mut s = from.pop()?;
        if s.path == self.now.path { s.saved = self.now.saved.clone() }
        to.push(std::mem::replace(&mut self.now, s));
        self.at = Instant::now() - Duration::from_secs(1); // the next change is a step of its own
        Some(self.now.clone())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn named(n: &str) -> Profile { Profile { name: n.into(), ..Profile::default() } }

    #[test]
    fn undo_redo_and_other_profiles() {
        let (a, b, c, other) = (named("a"), named("b"), named("c"), named("other"));
        let mut h = History::new(&a, &a, "a.json");
        assert!(h.step(true).is_none());
        h.track(&b, &a, "a.json", false);
        h.track(&b, &b, "a.json", false); // saved
        h.track(&c, &b, "a.json", false);
        h.track(&other, &other, "other.json", false); // loaded with unsaved changes in "c"
        let s = h.step(true).unwrap();
        assert_eq!((s.p.name.as_str(), s.saved.name.as_str(), s.path.as_str()), ("c", "b", "a.json"), "unsaved work is back");
        assert_eq!(h.step(true).unwrap().p.name, "b");
        let s = h.step(true).unwrap();
        assert_eq!((s.p.name.as_str(), s.saved.name.as_str()), ("a", "b"), "the file still holds b: going back is a change");
        assert!(!h.can(true));
        assert_eq!(h.step(false).unwrap().p.name, "b");
        h.track(&other, &b, "a.json", false); // a new change ends redo
        assert!(!h.can(false) && h.can(true));
    }

    #[test]
    fn a_drag_is_one_step() {
        let start = named("0");
        let mut h = History::new(&start, &start, "");
        for i in 1..=20 { h.track(&named(&i.to_string()), &start, "", true) }
        assert_eq!(h.step(true).unwrap().p.name, "0");
        assert!(!h.can(true));
        for i in 0..STEPS * 2 { h.track(&named(&format!("x{i}")), &start, "", false) }
        assert_eq!(h.undo.len(), STEPS);
    }
}
