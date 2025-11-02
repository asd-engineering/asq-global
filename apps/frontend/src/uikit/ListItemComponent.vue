<script lang="tsx">
import { VNode } from 'vue';
import className from 'classnames';
import { defineComponent, ref } from '@vue/composition-api';
import { Nullable } from '@/typings/global';

export default defineComponent({
  props: {
    item: {
      type: Object as () => Nullable<VNode>,
      default: null
    },
    expandable: {
      type: Boolean,
      default: false
    },
    expandedMode: {
      type: Boolean,
      default: false
    },
    noBorder: {
      type: Boolean,
      default: false
    }
  },
  setup(props) {
    const expanded = ref<boolean>(props.expandedMode);

    const triggerExpand = (item): void => {
      if (!props.expandable || !item) {
        return;
      }
      expanded.value = !expanded.value;
    };

    return {
      expanded,
      triggerExpand
    };
  },
  render(h) {
    const expandable =
      this.item?.componentOptions?.children?.length &&
      this.expandable &&
      this.item?.componentOptions?.propsData?.expandable !== false;
    return (
      <li class="we-list__wrapper">
        <div
          onClick={this.triggerExpand.bind(null, expandable)}
          class={className(['we-list__item'], {
            'we-list__item--expandable': expandable,
            'we-list__item--expanded':
              this.expanded &&
              this.item?.componentOptions?.children &&
              this.expandable &&
              this.noBorder
          })}
        >
          {expandable && (
            <i
              class={className(['we-list__arrow'], {
                'fa-solid fa-chevron-down fa-2xs': true,
                'fa-solid-open': this.expanded
              })}
            />
          )}
          {this.item}
        </div>

        {this.expanded &&
          expandable &&
          this.item?.componentOptions?.children?.map(item => item)}
      </li>
    );
  }
});
</script>

<style lang="scss" scoped>
.fa-solid {
  transition: transform 0.3s;
}
.fa-solid-open {
  transform: rotate(180deg);
}
</style>
