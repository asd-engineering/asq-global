import {
  ArticleStructuredDataType,
  SpaceStructuredDataType,
  VenueStructuredDataType
} from '@/util/structuredData';

type StructuredDataType =
  | ArticleStructuredDataType
  | SpaceStructuredDataType
  | VenueStructuredDataType
  | null
  | undefined;

export default function useStructuredData<T extends StructuredDataType>(): {
  injectStructuredData: (structuredData: T) => void;
  ejectStructuredData: () => void;
} {
  /**
   * Removes previously injected structured data from the head tag
   */
  const _removePrevInjected = (): void => {
    const allScripts: NodeListOf<HTMLScriptElement> =
      document.querySelectorAll('script');
    allScripts.forEach((el: HTMLScriptElement): void => {
      if (el.id === 'structuredData') {
        // Removing previously injected script to avoid duplication
        document.head.removeChild(el);
      }
    });
  };

  /**
   * Ejects structured data from the head tag
   */
  const ejectStructuredData = (): void => {
    _removePrevInjected();
  };

  /**
   * Injects structured data into the head tag
   * @param structuredData
   */
  const injectStructuredData = (structuredData: T): void => {
    if (structuredData) {
      _removePrevInjected(); // check prev injection and remove if needed
      const dataInjector: HTMLScriptElement = document.createElement('script');
      dataInjector.setAttribute('type', 'application/ld+json');
      dataInjector.setAttribute('id', 'structuredData');
      // Adding structured data into script tag
      dataInjector.appendChild(
        document.createTextNode(JSON.stringify(structuredData))
      );
      // Injection
      document.head.appendChild(dataInjector);
    }
  };

  return { injectStructuredData, ejectStructuredData };
}

export type UseStructuredDataReturn = ReturnType<typeof useStructuredData>;
