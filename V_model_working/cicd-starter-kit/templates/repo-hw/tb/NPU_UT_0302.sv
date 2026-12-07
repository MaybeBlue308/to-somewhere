// NPU_UT_0302: bộ đếm 4 bit wrap từ 15 về 0.
module tb;
  logic clk = 0, rst_n = 0, en = 0;
  logic [3:0] count;
  npu_counter #(.W(4)) dut (.clk(clk), .rst_n(rst_n), .en(en), .count(count));
  always #5 clk = ~clk;
  initial begin
    #12 rst_n = 1; en = 1;
    repeat (16) @(posedge clk); #1;
    if (count === 4'd0) $display("NPU_UT_0302 PASS");
    else $display("NPU_UT_0302 FAIL: count=%0d sau 16 cạnh clock", count);
    $finish;
  end
endmodule
