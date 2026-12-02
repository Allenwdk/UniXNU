"""Execute the frontend's scheduling and failed-completion transitions on Linux."""
import ast
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
KIT = ROOT / 'drivers/AdrenoMetal'


class CallbackTransitions(unittest.TestCase):
    def test_scheduling_and_failure_share_one_private_lock(self):
        source = (KIT / 'NativeBridgeMetalFrontend.mm').read_text()
        begin = source.index('- (void)didSchedule {')
        scheduled = source[begin:source.index('\n// After completion', begin)]
        begin = source.index(' NSArray *scheduledHandlers=nil;', source.index('- (void)finish {'))
        failed = source[begin:source.index(' if(!watched.empty())', begin)].replace('nil', '(id)0')
        tree = ast.parse((KIT / 'tools/test-command-buffer-monitor.py').read_text())
        peer = next(node.value.value for node in tree.body if isinstance(node, ast.Assign)
                    and any(isinstance(target, ast.Name) and target.id == 'peer' for target in node.targets)
                    and isinstance(node.value, ast.Constant))
        peer = peer.replace('#include <atomic>', '#include <atomic>\n#include <cstdlib>')
        peer = peer.replace('    NSArray *_scheduledHandlers;',
                            '    bool _completionDelivered;\n    NSArray *_completedHandlers;\n    NSArray *_scheduledHandlers;')
        peer = peer.replace('- (void)didSchedule;', '- (void)didSchedule;\n- (void)finishRefusal;')
        transition = '- (void)finishRefusal {\n' + failed + '\n for(MTLCommandBufferHandler block in completedHandlers)block((id<MTLCommandBuffer>)self);\n}'
        peer = peer.replace('METHOD', scheduled + '\n' + transition)
        peer = peer[:peer.index('int main() {')] + r'''
int main() {
 for(bool failureFirst : {false,true}) {
  NBCommandBuffer *command=[NBCommandBuffer new];
  new (&command->_callbackLock) std::mutex;
  new (&command->_schedulingDelivered) std::atomic<bool>(false);
  command->_completionDelivered=false;
  command->_scheduledHandlers=[NSArray new];command->_completedHandlers=[NSArray new];
  Group scheduled;command->_schedulingHandlers=&scheduled;
  std::atomic<unsigned> calls{0};auto recorded=&calls;
  MTLCommandBufferHandler onScheduled=^(id<MTLCommandBuffer> cb) {
   std::lock_guard<std::mutex> guard(((NBCommandBuffer *)cb)->_callbackLock);
   if(recorded->fetch_add(1)!=0)std::abort();
  };
  MTLCommandBufferHandler onCompleted=^(id<MTLCommandBuffer> cb) {
   std::lock_guard<std::mutex> guard(((NBCommandBuffer *)cb)->_callbackLock);
   if(recorded->fetch_add(1)!=1)std::abort();
  };
  command->_scheduledHandlers->item=(id)onScheduled;command->_completedHandlers->item=(id)onCompleted;
  std::thread worker;
  @synchronized(command) {
   worker=std::thread([command,failureFirst] {
    if(!failureFirst)[command didSchedule];
    [command finishRefusal];[command didSchedule];[command finishRefusal];
   });
   std::unique_lock<std::mutex> guard(scheduled.lock);
   if(!scheduled.changed.wait_for(guard,std::chrono::milliseconds(400),[&]{return scheduled.leaves==1;}))std::abort();
  }
  worker.join();
  if(calls!=2 || scheduled.leaves!=1 || !command->_completionDelivered)return 1;
 }
 std::puts("PASS: scheduled callbacks precede completion once on success/failure, outside caller/public/private locks");
}
'''
        with tempfile.TemporaryDirectory(prefix='metal-callback-') as directory:
            path = Path(directory)
            (path / 'test.mm').write_text(peer)
            subprocess.run(['clang++', '-std=c++17', '-fblocks', '-fobjc-runtime=gcc', '-pthread',
                            '-Wall', '-Wextra', '-Werror', str(path / 'test.mm'), '-lobjc', '-o', str(path / 'test')], check=True)
            subprocess.run([str(path / 'test')], check=True, timeout=5)


if __name__ == '__main__':
    unittest.main()
