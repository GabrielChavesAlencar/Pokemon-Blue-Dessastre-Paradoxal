# Tests the exact reader, with a synthetic one-time sharing violation only.
require "tmpdir"
Dir.mktmpdir do |dir|
  ENV["BLUE_KALOS_WALK_PROOF"]=dir
  ENV["BLUE_KALOS_WALK_SAVE"]=dir
  ENV["BLUE_KALOS_WALK_NONCE"]="a"*32
  load File.expand_path(ARGV.fetch(0))
  input=File.join(dir,"request-1.txt")
  raw=ENV["BLUE_KALOS_WALK_NONCE"]+"|5004|104|use"
  File.binwrite(input,raw)
  ics=Class.new do
    @count=0
    class << self
      attr_accessor :count
    end
  end
  test=Module.new do
    define_method(:binread) do |name,*args|
      if name==input && ics.count==0
        ics.count+=1
        raise Errno::EACCES,name
      end
      super(name,*args)
    end
  end
  File.singleton_class.prepend(test)
  raise "Sharing failure acted on a request" unless BlueKalosNativeWalk.read_owned_request(input).nil?
  raise "The retry accepted wrong bytes" unless BlueKalosNativeWalk.read_owned_request(input)==raw
  raise "The retry advanced the request without the normal handler" unless
    BlueKalosNativeWalk.instance_variable_get(:@serial)==1 &&
    File.binread(File.join(dir,"owned_request_sharing_retry.txt"))==ENV["BLUE_KALOS_WALK_NONCE"]+",1"
end
puts "MAPID_WINDOWS_KALOS_R05_WINDOWS_REQUEST_CONTRACT_OK access_denied_retried=true same_bytes=true same_request=true native=false"
