<script lang="tsx">
import className from 'classnames';
import ListItem from '@/uikit/ListItemComponent.vue';
import { defineComponent } from '@vue/composition-api';

export default defineComponent({
  components: {
    ListItem
  },
  props: {
    expandable: {
      type: Boolean,
      default: true
    },
    last: {
      type: Boolean,
      default: true
    },
    expandedMode: {
      type: Boolean,
      default: false
    }
  },
  render(h) {
    /** Wrong Typescript typings for a component  */
    const Item = ListItem as any;
    return (
      <ul
        class={className(['we-list'], {
          'we-list--no-last-underline': !this.last
        })}
      >
        {this.$slots.default &&
          Object.values(this.$slots.default.filter(({ tag }) => tag)).map(
            item => (
              <Item
                expandable={this.expandable}
                item={item}
                expandedMode={this.expandedMode}
              />
            )
          )}
      </ul>
    );
  }
});
</script>

<style lang="scss">
@use 'src/shared/scss/base/var';

.we-list {
  &__arrow {
    position: absolute;
    right: -9px;
    top: 50%;
    transform: translateY(-50%);
  }
  &__wrapper {
    padding: 0;
    margin: 0;
    list-style: none;
  }

  &__item {
    position: relative;
    font-size: 18px;
    padding: 9px 0;
    list-style: none;
    word-break: break-all;
    border-bottom: var.$border-1-dark-4;
    &:empty {
      display: none;
    }
    &--expandable {
      cursor: pointer;
    }
    &--expanded {
      border-color: var.$dark-1;
    }
  }
  &--no-last-underline &__wrapper:last-child &__item {
    border-bottom: 0;
  }
}
</style>
