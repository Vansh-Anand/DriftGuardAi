import React, { createContext, useContext, useState } from 'react';

const DriftJobContext = createContext();

export function DriftJobProvider({ children }) {
  const [pendingDriftJob, setPendingDriftJob] = useState(null);

  const clearPendingDriftJob = () => setPendingDriftJob(null);

  return (
    <DriftJobContext.Provider value={{ pendingDriftJob, setPendingDriftJob, clearPendingDriftJob }}>
      {children}
    </DriftJobContext.Provider>
  );
}

export function useDriftJob() {
  return useContext(DriftJobContext);
}
