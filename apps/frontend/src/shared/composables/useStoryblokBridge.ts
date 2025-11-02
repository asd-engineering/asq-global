import { Ref, ref, watch, getCurrentInstance } from '@vue/composition-api';

/**
 * Check if the Storyblok bridge exists in the DOM
 */
const checkStoryblokBridgeExists = (): boolean => {
  const existingScript: HTMLElement = document.getElementById('storyblokBridge');
  return !!existingScript;
}

/**
 * Build the Storyblok bridge by adding the script to the DOM and calling the given callback.
 * If the bridge already exists, the callback is called immediately.
 * @param callback
 */
const buildBridge = (callback): void => {
  const bridgeExists: boolean = checkStoryblokBridgeExists();

  if (!bridgeExists) {
    const script: HTMLScriptElement = document.createElement('script');
    script.src = '//app.storyblok.com/f/storyblok-v2-latest.js';
    script.id = 'storyblokBridge';
    document.head.appendChild(script);
    script.onload = (): void => {
      callback();
    };
  } else {
    callback();
  }
}

export function useStoryblokBridge(story: Ref): {} {
  const instance = getCurrentInstance();
  const bridge = ref<any>(null);
  const isInEditor = ref<boolean>(false);

  buildBridge((): void => {
    const { StoryblokBridge } = window;
    bridge.value = new StoryblokBridge();
  });

  /**
   * Watch the bridge value and call pingEditor to see if the user is in the editor
   */
  watch(
    () => bridge.value,
    (): void => {
      if (bridge.value) {
        // Call pingEditor to see if the user is in the editor
        // https://www.storyblok.com/docs/Guides/storyblok-latest-js
        bridge.value.pingEditor((): void => {
          isInEditor.value = bridge.value.isInEditor();
        })
      }
    }
  )

  /**
   * Watch the isInEditor value and listen for input events
   */
  watch(
    () => isInEditor.value,
    (): void => {
      if (!isInEditor.value || !instance) return;

      /**
       * Listen for input events and update the story on the page if the event is for the current story
       */
      bridge.value.on('input', (event: any): void => {
        if (event.story.content._uid === story.value.content._uid) {
          story.value = event.story;
        }
      });

      /**
       * Listen for publish events and refetch the story from backend with a delay of 2 seconds.
       * This is to ensure that the published story is available from the server when the event is emitted.
       */
      bridge.value.on('published', (event: any): void => {
        setTimeout((): void => {
          instance.$emit('storyPublished', event);
        }, 2000);
      });
    }
  )

  return {};
}
