//! Holds the simulation for Godot. A tick may run beside the drawing: whoever asks for the simulation meanwhile waits until it is done.
use crate::sim::{Sim, crew};
use std::cell::{Cell, RefCell, UnsafeCell};
use std::sync::mpsc::{Receiver, channel};
use std::time::Instant;

#[derive(Default)]
pub struct Hold {
    sim: UnsafeCell<Option<Box<Sim>>>,
    away: Cell<Option<Receiver<(Box<Sim>, f32)>>>,
    /// Milliseconds of the ticks since they were last asked for.
    pub times: RefCell<Vec<f32>>,
    pub last: Cell<f32>,
}

impl Hold {
    pub fn new(s: Sim) -> Self {
        Hold { sim: UnsafeCell::new(Some(Box::new(s))), ..Default::default() }
    }

    fn note(&self, time: f32) {
        self.last.set(time);
        let mut t = self.times.borrow_mut();
        if t.len() > 20000 {
            t.clear(); // nobody asks
        }
        t.push(time);
    }

    fn back(&self) {
        if let Some(rx) = self.away.take() {
            let (sim, time) = rx.recv().expect("a tick failed");
            self.note(time);
            // Safety: only the main thread has this object, and nobody borrowed the simulation, for it was not here.
            unsafe { *self.sim.get() = Some(sim) };
        }
    }

    pub fn as_ref(&self) -> Option<&Sim> {
        self.back();
        // Safety: `sim` changes only in `back`, while it is away, and through `&mut self`.
        unsafe { (*self.sim.get()).as_deref() }
    }

    pub fn as_mut(&mut self) -> Option<&mut Sim> {
        self.back();
        self.sim.get_mut().as_deref_mut()
    }

    pub fn iter(&self) -> impl Iterator<Item = &Sim> {
        self.as_ref().into_iter()
    }

    pub fn step(&mut self) {
        let from = Instant::now();
        self.as_mut().expect("setup first").careful_step();
        self.note(from.elapsed().as_secs_f32() * 1000.0);
    }

    /// Starts a tick on other threads and returns at once.
    pub fn step_beside(&mut self) {
        self.back();
        let Some(mut sim) = self.sim.get_mut().take() else { return };
        let (tx, rx) = channel();
        crew().spawn(move || {
            let from = Instant::now();
            sim.careful_step();
            let _ = tx.send((sim, from.elapsed().as_secs_f32() * 1000.0));
        });
        self.away.set(Some(rx));
    }
}
