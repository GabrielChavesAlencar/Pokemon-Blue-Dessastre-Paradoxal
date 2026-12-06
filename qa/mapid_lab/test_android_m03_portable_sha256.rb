require "tmpdir"
require "digest"
load ARGV.fetch(0)
hash = BlueM03PortableSHA256
raise unless hash.hexdigest("") == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
raise unless hash.hexdigest("abc") == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
[55,56,63,64,65,119,120,511,67271].each do |n|
  payload = Random.new(n).bytes(n)
  raise unless hash.hexdigest(payload) == Digest::SHA256.hexdigest(payload)
end
expected = Digest::SHA256.hexdigest(Random.new(7).bytes(67271))
Object.send(:remove_const, :Digest)
Dir.mktmpdir do |d|
  path = File.join(d, "Game.rxdata")
  File.binwrite(path, Random.new(7).bytes(67271))
  raise unless hash.file_hexdigest(path) == expected
  File.truncate(path, hash::LIMIT + 1)
  begin
    hash.file_hexdigest(path)
    raise "oversized save accepted"
  rescue ArgumentError
  end
end
puts "M03_PORTABLE_SHA256_OK cases=13 digest_extension_required=false"
