import { useEffect, useState } from 'react';
import { useAppStore } from '../stores/appStore';
import { kernelService } from '../services/kernelService';
import type { StreamEvent } from '../types';
import { Loader2, CheckCircle, AlertCircle } from 'lucide-react';

interface StreamViewProps {
  executionId: string;
}

export function StreamView({ executionId }: StreamViewProps) {
  const [events, setEvents] = useState<StreamEvent[]>([]);
  const [status, setStatus] = useState<'running' | 'complete' | 'error'>('running');
  const { setIsExecuting, addMessage } = useAppStore();

  useEffect(() => {
    const eventSource = kernelService.createStreamConnection(executionId);

    eventSource.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        const payload = data.payload || data;

        const streamEvent: StreamEvent = {
          event: payload.event || data.event || 'unknown',
          data: payload,
          timestamp: new Date(),
        };

        setEvents((prev) => [...prev, streamEvent]);

        // Handle completion
        if (payload.event === 'AGENT_COMPLETED') {
          setStatus('complete');
          setIsExecuting(false);

          // Add completion message
          addMessage({
            id: Date.now().toString(),
            role: 'assistant',
            content: `âœ… Task Complete\n\n${payload.summary || 'Execution finished successfully'}`,
            timestamp: new Date(),
            agent_selected: payload.agent,
            files_modified: payload.files_modified || [],
            duration: payload.duration,
            tokens_used: payload.tokens_used,
          });

          eventSource.close();
        }
      } catch (error) {
        console.error('Stream parsing error:', error);
      }
    };

    eventSource.onerror = () => {
      setStatus('error');
      setIsExecuting(false);
      eventSource.close();
    };

    return () => {
      eventSource.close();
    };
  }, [executionId, setIsExecuting, addMessage]);

  return (
    <div className="mt-4 glass-panel p-4">
      <div className="flex items-center gap-2 mb-4">
        {status === 'running' && <Loader2 className="w-5 h-5 text-sovereign-cyan animate-spin" />}
        {status === 'complete' && <CheckCircle className="w-5 h-5 text-green-500" />}
        {status === 'error' && <AlertCircle className="w-5 h-5 text-red-500" />}
        
        <h3 className="text-lg font-bold">
          {status === 'running' && 'ðŸ”„ Execution in Progress'}
          {status === 'complete' && 'âœ… Execution Complete'}
          {status === 'error' && 'âŒ Execution Error'}
        </h3>
      </div>

      <div className="space-y-2 max-h-96 overflow-y-auto">
        {events.map((event, i) => (
          <div
            key={i}
            className="text-sm p-3 bg-sovereign-panel-light rounded-lg border border-sovereign-border"
          >
            <div className="flex items-center gap-2 mb-1">
              <span className="text-xs text-sovereign-text-dim">
                [{event.timestamp.toLocaleTimeString()}]
              </span>
              <span className="text-xs font-medium text-sovereign-cyan">
                {event.event}
              </span>
            </div>

            {renderEventData(event)}
          </div>
        ))}
      </div>
    </div>
  );
}

function renderEventData(event: StreamEvent): JSX.Element | null {
  const { data } = event;

  switch (event.event) {
    case 'AGENT_STARTED':
      return (
        <div className="text-sovereign-text">
          ðŸ¤– Starting agent: <span className="font-medium">{data.agent}</span>
          {data.model && (
            <span className="text-sovereign-text-dim ml-2">
              ({data.model.split('/').pop()?.split(':')[0]})
            </span>
          )}
        </div>
      );

    case 'REASONING':
      return <div className="text-sovereign-text">ðŸ’­ {data.content || data}</div>;

    case 'HANDOFF':
      return (
        <div className="text-sovereign-text">
          ðŸ”„ Handoff: <span className="font-medium">{data.from}</span> â†’{' '}
          <span className="font-medium">{data.to}</span>
          {data.reason && <div className="text-xs mt-1 text-sovereign-text-dim">{data.reason}</div>}
        </div>
      );

    case 'FILE_OPERATION':
      return (
        <div className="text-sovereign-text">
          ðŸ“ {data.action}: <span className="font-medium">{data.file}</span>
          {data.line && <span className="text-sovereign-text-dim"> (line {data.line})</span>}
        </div>
      );

    case 'AGENT_COMPLETED':
      return (
        <div className="text-green-400 font-medium">
          âœ… {data.summary || 'Task completed successfully'}
        </div>
      );

    case 'error':
      return <div className="text-red-400">âŒ Error: {data.message || data}</div>;

    default:
      return (
        <div className="text-sovereign-text-dim text-xs">
          {JSON.stringify(data, null, 2)}
        </div>
      );
  }
}
