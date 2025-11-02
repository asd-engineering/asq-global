<!-- eslint-disable vue/one-component-per-file -->
<script lang="tsx">
import { defineComponent, PropType } from '@vue/composition-api';
import { Translation } from '@/typings/general';

export const Option = defineComponent({
  props: {
    label: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    value: {
      type: [Boolean, String, Array, Object, Number],
      default: () => null
    }
  },
  render(h) {
    return (
      <div
        onClick={() => this.$emit('select', this.$props.value)}
        class="ui-toggle-option"
      >
        {this.$props.label}
      </div>
    );
  }
});

export const Toggle = defineComponent({
  name: 'Toggle',
  props: {
    value: {
      type: [Boolean, String, Array, Object, Number],
      default: () => undefined
    },
    disabled: {
      type: Boolean,
      default: false
    }
  },
  render(h) {
    const children = this.$slots.default
      .filter(({ tag }) => tag)
      .map(item => ({
        ...item,
        componentOptions: {
          ...item.componentOptions,
          listeners: Object.assign({}, item.componentOptions.listeners, {
            select: (val: any) =>
              !this.$props.disabled ? this.$emit('input', val) : null
          })
        }
      }));

    const values = children.map(
      item => item?.componentOptions?.propsData?.value
    );
    const activeIndex = values?.findIndex(item => item === this.$props.value);
    const classNames = `ui-toggle${this.$props.disabled ? ' disabled' : ''}`;

    return (
      <div class={classNames}>
        <div
          class="ui-toggle--active"
          style={{
            width: `calc((100% - 4px) / ${children.length})`,
            transform: `translateX(${(~activeIndex && activeIndex) * 100}%)`
          }}
        />
        {children}
      </div>
    );
  }
});

export default Toggle;
</script>

<style scoped lang="scss">
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.ui-toggle {
  background-color: var.$blue-4;
  border-radius: 6px;
  padding: 2px;
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;

  &.disabled {
    opacity: 0.7;
    background-color: var.$gray-border;
    .ui-toggle-option {
      cursor: not-allowed;
    }
  }

  &-option {
    cursor: pointer;
    padding: 5px 12px;
    flex: 1 1 0;
    text-align: center;
    z-index: 2;
    @include mixins.font-12px-18lh-Bold-Upper;
  }

  &--active {
    border: var.$border-1-blue-2;
    flex: 1 1 0;
    background-color: var.$white;
    border-radius: 4px;
    position: absolute;
    box-shadow: 0 1px 2px 0 rgba(0, 0, 0, 0.6);
    height: calc(100% - 5px);
    top: 2px;
    transition: transform 0.2s;
    width: 50%;
    left: 2px;
  }
}
</style>
