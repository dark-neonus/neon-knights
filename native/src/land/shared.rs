//! A part of the land that several snapshots of it share. It is copied only when someone changes it while another still reads it:
//! a fallen gate then costs one layer of the map, not all of them.
use std::ops::{Deref, DerefMut};
use std::sync::Arc;

#[derive(Clone, Default, PartialEq)]
pub struct Shared<T>(Arc<T>);

impl<T> Deref for Shared<T> {
    type Target = T;
    #[inline]
    fn deref(&self) -> &T {
        &self.0
    }
}

impl<T: Clone> DerefMut for Shared<T> {
    #[inline]
    fn deref_mut(&mut self) -> &mut T {
        Arc::make_mut(&mut self.0)
    }
}

impl<T> From<T> for Shared<T> {
    fn from(t: T) -> Self {
        Self(Arc::new(t))
    }
}

impl<X> FromIterator<X> for Shared<Vec<X>> {
    fn from_iter<I: IntoIterator<Item = X>>(all: I) -> Self {
        Vec::from_iter(all).into()
    }
}
