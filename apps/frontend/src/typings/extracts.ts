import { Ref } from '@vue/composition-api';

export type ExtractArray<T> = T extends Array<infer V> ? V : T;

export type FromPromise<T> = T extends Promise<infer D> ? D : T;

export type FromRef<T> = T extends Ref<infer P> ? P : T;
