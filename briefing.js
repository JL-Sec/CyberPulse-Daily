
function revealLinkedStory() {
  const story = document.getElementById(location.hash.slice(1))?.querySelector('details.story');
  if (story) story.open = true;
}
revealLinkedStory();
window.addEventListener('hashchange', revealLinkedStory);

let collapsedStories = [];
window.addEventListener('beforeprint', () => {
  collapsedStories = [...document.querySelectorAll('.story:not([open])')];
  for (const story of collapsedStories) story.open = true;
});
window.addEventListener('afterprint', () => {
  for (const story of collapsedStories) story.open = false;
  collapsedStories = [];
});
